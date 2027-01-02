// surface.hlsli - the light of one point of a surface, from every light of the frame (docs/DESIGN.md 6.3, 6.10, 6.11): the sky, the sun or the moon in steps with
//                 its shadow and the clouds', the contact shadow of the traveller, the lamps, the wet of the rain and the glow of the sea. One function for the
//                 town, the ground and the grass on it (SurfaceShade), so that a blade takes the light of the ground it grows from. Rejected: a
//                 shorter recipe of its own for the grass, which shows as a patch of another tone round every tuft, most at dusk and at night.
// Ground:         GroundSurface is a point of the terrain: its colour from the map of the kinds (ground.hlsli), painted as the stone is. Read by PSMain and
//                 by the vertex shader of the grass (grass.hlsli), so nothing here asks for a derivative: the caller hands over how much changes over a pixel.
// Needs:          every part of shaders/models.hlsl before it (ground, scenelight, atmosphere, water).
#ifndef DL_SURFACE_HLSLI
#define DL_SURFACE_HLSLI

#define ROOM_HUE float3(1.08, 1.0, 0.87) // TUNE: the hue of the light that the pale walls of a room hand on

struct Surface
{
    float3 position;
    float3 normal;   // unit
    float3 relief;   // what is added to the normal for the lamps alone: small edges (masonry.hlsli)
    float3 albedo;   // linear
    float own;       // OwnColour of the material, before the paint of the city: its uneven warm blocks would tell one face of a grey rock for wood
    float shine;     // the strength of its highlight
    float power;     // how sharp the highlight is
    float gloss;     // how much of a mirror it is, dry (Polish)
    bool metal;      // what it mirrors takes its colour
    bool indoor;     // in a room, which sees no sky
    float glow;      // light of its own
    float occlusion; // how much of the sky it sees, in steps (OcclusionSteps)
    float rim;       // the part of the rim of light it takes
    float ndlWidth;  // how much the cosine to the sun changes over a pixel: the soft edge of a step of the sun
    float wet;       // how much of the sheen of the rain it takes: 1 stone and soil, less for grass
    float open;      // how much of the rain reaches it: 1 under the sky, 0 under a roof (RainOpen)
    float joint;     // the share of it in a joint of a paving, where more of the rain stands (ground.hlsli GroundAlbedo)
    bool glass;      // a window's pane, which mirrors the sky where it is not lit
    float band;      // 0 .. 1: on a pane, the slanted shine (GlassBand)
    float room;      // how far the sky's light has lost its hue between the walls of a room (RoomLight), 0 outdoors
};

// The stone of the city: blocks of about 0.7 m that are a little uneven, with moss on what looks up, then painted by hand and damp near the water.
float3 CityAlbedo(float3 albedo, float3 p, float3 n, StyleParams style)
{
    const float3 cell = floor(p * 1.4 + n * 0.01);
    const float grain = frac(sin(dot(cell, float3(12.9898, 78.233, 37.719))) * 43758.5453);
    albedo *= tint * lerp(1.0, lerp(0.62, 1.0, grain), weathering);
    const float up = saturate(n.y * 2.0 - 1.0);
    albedo = lerp(albedo, float3(0.035, 0.07, 0.03), up * weathering * 0.55 * grain);
    return PaintAlbedo(albedo, p, n, NearSea(p.y), style);
}

// The style of the frame for a surface whose cosine to the sun changes by `ndlWidth` over a pixel: the edge of a step of the sun is toon_edge pixels wide; a flat face
// has no change of the cosine, so its step is hard.
StyleParams StyleAt(float ndlWidth)
{
    StyleParams style = Style();
    style.toonEdge = ndlWidth * (styleMisc.w > 0.0 ? styleMisc.w : 1.5);
    return style;
}

// The town seen from straight above, over the ground of the shore map (render/ModelsShadow.cpp DrawCoverMap).
Texture2D<float> coverMap : register(t22);

// How much of the rain reaches a point of a surface of normal n: 1 under the open sky, 0 under a roof, an arch or in a room. The point is
// asked a step off a wall, past its eaves (a room is wider than the step); the line under the eaves wavers by a hand or two. Four places round the
// point are asked and one open one is enough: a cord of bunting, a wire or the head of a lamp post keeps nothing dry.
float RainOpen(float3 p, float3 n)
{
    if (styleLight.y < 0.5)
    {
        return 1.0;
    }
    const float waver = 0.3 * (WetNoise(p.x * 1.7, p.z * 1.7) - 0.5);
    const float3 q = p + n * (COVER_OFF_WALL * (1.0 - saturate(n.y))) + float3(waver, 0.0, waver);
    const float2 uv = (q.xz - shoreMap.xy) * shoreMap.zw;
    const float depth = CoverDepth(q.y + COVER_OVER);
    float open = 0.0;
    for (int i = 0; i < 4; ++i)
    {
        const float2 side = float2((i & 1) != 0 ? COVER_THIN : -COVER_THIN, (i & 2) != 0 ? COVER_THIN : -COVER_THIN);
        open = max(open, coverMap.SampleCmpLevelZero(shadowSampler, uv + side * shoreMap.zw, depth));
    }
    return open;
}

// The terrain at a point, of the colour `albedo` (ground.hlsli). `city`: painted as the stone of the city is (the land; the bed of the sea is bare). KEEP IN SYNC: the shine of the ground's material (scene/TownBake.h AddPolygon).
Surface GroundSurface(float3 p, float3 n, float3 albedo, float ndlWidth, bool city)
{
    Surface s;
    s.position = p;
    s.normal = n;
    s.relief = float3(0.0, 0.0, 0.0);
    s.room = 0.0;
    s.albedo = albedo;
    s.own = OwnColour(albedo);
    if (city)
    {
        s.albedo = CityAlbedo(s.albedo, p, n, StyleAt(ndlWidth));
    }
    s.shine = 0.04;
    s.power = 8.0;
    s.gloss = 0.0;
    s.metal = false;
    s.indoor = false;
    s.glow = 0.0;
    s.occlusion = 1.0;
    s.rim = city ? styleToon.w : 1.0; // the city has less rim than what keeps its own colour
    s.ndlWidth = ndlWidth;
    s.wet = 1.0;
    s.open = 1.0;
    s.joint = 0.0;
    s.glass = false;
    s.band = 0.0;
    return s;
}

// The lamps of the moment in the film of water on the stone at p: each in the lobe of the film (reflect.hlsli WaterLobe), as the sea has
// them, over twice the range of its light: the place that mirrors a lamp lies between it and the eye, often outside the lamp's own pool.
float3 FilmLamps(float3 p, float3 n, float3 v, float2 spread)
{
    float3 sum = float3(0.0, 0.0, 0.0);
    const int count = LitLampCount();
    [loop]
    for (int i = 0; i < count; ++i)
    {
        const float3 toLamp = lampPos[i].xyz - p;
        const float metres = length(toLamp);
        const float reach = saturate(1.0 - metres / (lampPos[i].w * 2.0));
        if (reach > 0.0)
        {
            sum += lampTint[i].xyz * (reach * reach * WaterLobe(n, v, toLamp / metres, spread));
        }
    }
    return RainFilmLimit(LeanToHue(sum, lampLight.rgb, 1.0) * RAIN_FILM_LAMP) * RainFilmGrain(p.x, p.z, length(eye - p) * gradeMoment.z / max(v.y, 0.02));
}

// What the contact shadow under the feet of the traveller and of the other people (6.7) leaves of the light at a point: the sun, the sky and the lamps are taken by one amount, so
// the ground keeps its hue and gets darker; contact.w (the radius) is 0 in first person and the light stays as it was.
float ContactLeft(Surface s, float3 l)
{
    const float3 lightFlat = float3(-l.x, 0.0, -l.z);
    const float3 away = dot(lightFlat, lightFlat) > 0.0025 ? normalize(lightFlat) : float3(0.0, 0.0, 0.0);
    float left = 1.0 - ContactShade(s.position - contact.xyz, s.normal.y, away, contact.w, contactShape.x, contactShape.y, contactShape.z, contactShape.w);
    [loop]
    for (int i = 0; i < CONTACT_OTHERS && contactOthers[i].w > 0.0; ++i)
    {
        // the darkest one counts, not their product: two people close together stand on one shadow
        left = min(left, 1.0 - ContactShade(s.position - contactOthers[i].xyz, s.normal.y, away, contactOthers[i].w, contactShape.x, contactShape.y,
                                            contactShape.z, contactShape.w));
    }
    return left;
}

// What is left of the sun or the moon at a point: the shadow and the clouds, then a part of the occlusion, the cover over the ground and the contact
// shadow (`left`, ContactLeft). `diffuse` the cosine to the light, `cloud` how much a cloud takes, `view` the debug view (1: no shadow, no clouds).
float SunLeft(Surface s, float3 l, float diffuse, float cloud, int view, float left)
{
    float sun = 1.0;
    if (view != 1)
    {
        sun = SunInRooms(s.position, ShadowOnTown(s.position, s.normal, diffuse)) * CloudShade(s.position, l, time, cloud);
    }
    sun *= lerp(1.0, s.occlusion, styleArt.x);
    sun *= lerp(1.0, COVER_MOON, saturate(s.normal.y) * (1.0 - s.open));
    sun *= left;
    return sun;
}

// How much of its colour the sky loses in a pane (0 .. 1): with all of it a noon's window was a blue sheet
#define GLASS_GREY 0.35

// A glass that is not lit mirrors a part of the sky of the moment (6.12) over the light `shaded` of the room or the curtain behind it: the sky on the mirrored ray, held a little over the horizon
// (the street it would mirror below is about as dark as the room behind), in the shade of what overhangs it. On the clear night it is held as high as the
// fog reads the sky (fog_sky): the band over the horizon is brighter than the walls, and a dark window in it would look lit; and a part of its
// colour is lost to the eye, as a stone's is (NightBlue).
float3 GlassShade(Surface s, float3 v, float3 shaded)
{
    const float3 mirrored = reflect(-v, s.normal);
    const float3 sky = AtmosphereColour(normalize(float3(mirrored.x, max(mirrored.y, 0.15 + cloudRim.w), mirrored.z)), 1.0) * s.occlusion;
    const float dim = dot(sky, float3(0.2126, 0.7152, 0.0722));
    return lerp(GlassMirror(shaded, lerp(sky, dim, max(nightBlue.w, GLASS_GREY)), saturate(dot(s.normal, v)), s.band), shaded, saturate(s.glow));
}

// The film of water `film` (0 .. 1) on level stone, over its light `shaded`: the stone darker, over it the sky in the way the eye meets it there (the map
// of the sky at a level that blurs it as wet stone does) and the streaks of the lamps. `left`: ContactLeft.
float3 FilmShade(Surface s, float3 v, float3 shaded, float film, float left)
{
    const float3 r = reflect(-v, s.normal);
    const float3 sky = skyMap.SampleLevel(skyMapSampler, SkyMapUv(float3(r.x, max(r.y, 0.02), r.z)), 3.0).rgb * (left * s.occlusion);
    const float mirror = film * RainFilmMirror(dot(s.normal, v));
    return lerp(shaded * (1.0 - RAIN_FILM_DARK * film), sky, mirror) + FilmLamps(s.position, s.normal, v, float2(RAIN_FILM_LONG, RAIN_FILM_WIDE)) * (mirror * s.occlusion);
}

// UNITS: the slope variance of a smooth dry thing, along the view and across it, for the image of a light on it: worn stone and oiled boards are smooth, not flat
#define POLISH_LONG 0.030f
#define POLISH_WIDE 0.0060f
#define POLISH_LAMP 0.9f // how strong the image of a lamp is on it, beside that on the film of the rain
#define POLISH_SUN 0.55f // ... and that of the sun

// What a smooth dry surface mirrors, over its light `shaded`: the sky in the way the eye meets it, the lamps and a low sun as soft streaks that run toward the eye (the houses come
// with the pass of wetground.hlsli, which has the picture). It is the film of the rain once more, thinner: one model, and how smooth each material is stands in one
// table (paintwork.hlsli PAINT_KINDS). Brass gives what it mirrors its own colour; plaster, earth and cloth have no gloss and never come here. `sun`: what is left of the sun there.
float3 Polish(Surface s, float3 l, float3 v, float3 shaded, float sun, float left)
{
    const float3 r = reflect(-v, s.normal);
    const float mirror = s.gloss * PolishMirror(dot(s.normal, v)) * s.occlusion;
    const float3 tone = s.metal ? 1.6 * s.albedo : float3(1.0, 1.0, 1.0);
    // the sky as blurred as the thing is rough; a ray that goes down from a wall meets the ground, which is not asked
    const float3 sky = skyMap.SampleLevel(skyMapSampler, SkyMapUv(float3(r.x, max(r.y, 0.02), r.z)), lerp(5.0, 3.0, s.gloss)).rgb * left;
    const float open = s.indoor ? 0.0 : smoothstep(-0.25, 0.0, r.y);
    float3 lights = lightColor * (POLISH_SUN * sun * WaterLobe(s.normal, v, l, float2(POLISH_LONG, POLISH_WIDE)));
    [branch]
    if (sunWindows.x < 0.5) // (the daylight of the rooms is a light without a bulb: nothing to mirror)
    {
        lights += POLISH_LAMP * FilmLamps(s.position, s.normal, v, float2(POLISH_LONG, POLISH_WIDE));
    }
    return lerp(shaded, sky * tone, mirror * open) + lights * tone * mirror;
}

// The light of the sky on the wall of a room. It comes in at a few windows and goes from wall to wall, so every wall gets the light of all of them, in the hue of the pale wash:
// with the sky's own hue on each side, one wall of an evening's room was pink and the next violet.
float3 RoomLight(float3 skyLight, float room)
{
    const float3 luma = float3(0.2126, 0.7152, 0.0722);
    return lerp(skyLight, dot(skyLight, luma) / dot(ROOM_HUE, luma) * ROOM_HUE, room);
}

// The light the surface sends to the eye, before the air (ThroughAir). `sun`: what the shadow, the clouds and the contact shadow leave of the sun there. The debug
// views of gradeParams.z leave a light out (1 the shadow, 2 the lamps) or keep only the lamps (4).
float3 SurfaceShade(Surface s, out float sun)
{
    const float3 n = s.normal;
    const float3 l = normalize(toLight);
    const float3 v = normalize(eye - s.position);
    const float3 h = normalize(l + v);
    const StyleParams style = StyleAt(s.ndlWidth);
    // a sky above and a ground below: a surface that looks up gets more light than one that looks down, and a face turned away from the light is dark but not black.
    // A face that looks up takes more of the sky's hue (skyFlat) than an upright one (skyUp): the night's ultramarine on the ground, the walls' own
    // hues kept. It comes in from a tilt of 26 degrees (n.y 0.9) to flat, so the pitched roofs (30 degrees and more) keep their own colour too.
    // On the clear night what has a colour of its own, the brown planks of a pier, takes the light of an upright face lying flat as well
    const float own = nightBlue.w > 0.0 ? s.own : 0.0;
    const float3 above = lerp(skyUp, skyFlat.rgb, saturate((n.y - 0.9) * 10.0) * (1.0 - own));
    float3 skyLight = lerp(skyDown, above, n.y * 0.5 + 0.5) * ambient * s.occlusion;
    skyLight = SkySide(skyLight, n, l, fogColor, skyZenith.rgb, lampLight.w);
    skyLight = RoomLight(skyLight, s.room);
    const float diffuse = saturate(dot(n, l));
    // wet stone in the rain of the storm night (6.11): darker, with a sheen, and it reflects the sky; not where the thing glows (styleMore.z is 0 in the dry sets of light)
    const float wetness = RainWetness(n.y, styleMore.z) * s.open * (1.0 - saturate(s.glow));
    // under a roof the stone is damp in that night: as dark as the wet, or the dry ground would shine beside it, without the sheen and the film
    const float3 albedo = RainDarken(s.albedo, RainWetness(n.y, styleMore.z) * (1.0 - saturate(s.glow)));
    // the sheen ends where the light leaves the face, in a cut one pixel wide (AAStep) just on the lit side
    const float sheenEnd = max(s.ndlWidth, 1.0e-4);
    const float lobe = pow(saturate(dot(n, h)), max(RainSheenPower(s.power, wetness), 1.0)) * RainSheenStrength(s.shine, wetness);
    const float shine = RainSheenLimit(lobe, wetness) * AAStep(0.5 * sheenEnd, diffuse, sheenEnd) * s.wet;
    const int view = (int)(gradeParams.z + 0.5);
    const float left = ContactLeft(s, l);
    sun = SunLeft(s, l, diffuse, style.cloud, view, left);
    float film = wetness > 0.0 ? RainFilm(s.position.x, s.position.z, n.y, wetness) * s.wet : 0.0;
    if (film > 0.0)
    {
        film = lerp(film, wetness, PAVING_JOINT_WATER * s.joint); // a joint lies a little lower than its slabs, so more of the rain stands in it
    }
    LampSum lamps = LampsAt(s.position, normalize(n + s.relief), v, albedo, s.shine, s.power);
    lamps.diffuse *= s.occlusion * left;
    skyLight *= left;
    // glow: light of its own (a lamp, a hint, an orb), the same on every side
    float3 shaded = StyleShade(albedo, n, l, v, skyLight, lightColor, sun, shine, s.glow, lamps.diffuse, lamps.specular, s.rim, style);
    if (s.glass)
    {
        shaded = GlassShade(s, v, shaded);
    }
    shaded += RainReflect(skyZenith.rgb * (left * s.occlusion), wetness) * s.wet; // the sky as drawn, where the face sees it
    [branch]
    if (film > 0.0)
    {
        shaded = FilmShade(s, v, shaded, film, left);
    }
    else if (s.gloss > 0.0)
    {
        shaded = Polish(s, l, v, shaded, sun, left);
    }
    // bare stone in the dim light of the clear night turns blue, away from the lamps (6.11)
    shaded = NightBlue(shaded * gradeParams.x, nightBlue.rgb, skyFlat.w, nightBlue.w * (1.0 - lamps.used) * (1.0 - own)) / gradeParams.x;
    if (view == 4)
    {
        shaded = albedo * lamps.diffuse + lamps.specular;
    }
    return shaded + albedo * SeaSpillAt(s.position, n); // the glowing sea lights the foot of a quay or a hull a little
}

#endif
