// water.hlsli - the sea (knobs.x 4, src/scene/SceneData.h kMatSea; docs/DESIGN.md 6.6): the walk of the reflected ray through the copy
//               of the picture (MarchReflection, the arithmetic in shaders/reflect.hlsli), the lights the water mirrors (WaterLights),
//               the pixel of the sea (SeaShade: the grid's and the far sea's, PSSky) and that of its grid (WaterPS, called by PSMain).
//               The swell and the ripples are in seawaves.hlsli. Part of
//               shaders/models.hlsl, which includes it after the copy of the picture (t3, t4, s1: sceneColour, SceneDepthAt), cbuffer
//               Object and struct VSOut.
// Needs:        shaders/lighting.hlsli, rain.hlsli, frame.hlsli, sky.hlsli, reflect.hlsli, scenelight.hlsli, atmosphere.hlsli,
//               seawaves.hlsli and seaglow.hlsli first.
#ifndef DL_WATER_HLSLI
#define DL_WATER_HLSLI

// The place on the screen (0 .. 1, from the top left) of the point `clip` of clip space, in front of the eye.
float2 ScreenOf(float4 clip)
{
    return clip.xy / clip.w * float2(0.5, -0.5) + float2(0.5, 0.5);
}

// How far (metres, along the view) the point `clip` of clip space lies behind what the picture of `size` pixels shows at its place. saturate and min
// keep the read on the screen: a point found between two steps may lie a little off it, and a Load past the edge gives 0.
float BehindPicture(float4 clip, float2 size)
{
    return clip.w - SceneDepthAt(min(saturate(ScreenOf(clip)) * size, size - 1.0));
}

// Where a step of the walk, `stepLength` metres long, went into the picture: halved between `front`, the last point before the picture, and `end`,
// the end of the step behind it.
float3 RefineHit(float3 front, float3 end, float stepLength, float2 size)
{
    float3 a = front;
    float3 b = end;
    for (int k = 0; k < SSR_REFINE; ++k)
    {
        const float3 m = (a + b) * 0.5;
        // in only if no farther behind the front than a ray could go since the last point before it: a thing far in front
        // of the one the ray meets (a rope before a wall) hides a point of the way, and is passed behind
        const float inside = BehindPicture(mul(float4(m, 1.0), viewProjection), size);
        if (inside > 0.0 && inside < SsrInside(stepLength) + 2.0 * length(m - a))
        {
            b = m;
        }
        else
        {
            a = m;
        }
    }
    return b;
}

// How many metres the ray from p in the direction r takes to leave the box of everything that stands (the ground of the shore map, REFLECT_ROUND
// wider, up to REFLECT_TOP); 0 when it never crosses it.
float LeavesIsland(float3 p, float3 r)
{
    const float3 low = float3(shoreMap.x - REFLECT_ROUND, -1000.0, shoreMap.y - REFLECT_ROUND);
    const float3 high = float3(shoreMap.x + 1.0 / shoreMap.z + REFLECT_ROUND, REFLECT_TOP, shoreMap.y + 1.0 / shoreMap.w + REFLECT_ROUND);
    const float3 way = float3(abs(r.x) < 1.0e-6 ? 1.0e-6 : r.x, max(r.y, 1.0e-6), abs(r.z) < 1.0e-6 ? 1.0e-6 : r.z);
    const float3 toLow = (low - p) / way;
    const float3 toHigh = (high - p) / way;
    const float3 enters = min(toLow, toHigh);
    const float3 leaves = max(toLow, toHigh);
    const float enter = max(max(enters.x, enters.y), max(enters.z, 0.0));
    const float leave = min(leaves.x, min(leaves.y, leaves.z));
    return enter < leave ? leave : 0.0;
}

// Where the ray from the water, or from wet ground (wetground.hlsli), at p in the direction r (unit) meets the picture (reflect.hlsli):
// xy the place on the screen, z how much of what is there to take (0 where the ray meets nothing on the screen), w the metres it went. The walk takes
// `steps` steps, each `grow` times the one before.
float4 MarchHit(float3 p, float3 r, int steps, float grow)
{
    if (r.y <= 0.0)
    {
        return float4(0.0, 0.0, 0.0, 0.0); // a ray into the water: it meets nothing of the town
    }
    float width;
    float height;
    sceneDepth.GetDimensions(width, height);
    const float2 size = float2(width, height);
    float3 before = p; // the last point in front of the picture
    float3 q = p;
    float stepLength = SSR_FIRST;
    const float last = LeavesIsland(p, r); // past it the ray meets nothing: most rays of the open sea end here, before the first step
    float walked = 0.0;
    float hidden = 0.0; // the metres walked since then behind something nearer ...
    float cover = 0.0;  // ... and the depth of that thing
    for (int i = 0; i < steps && walked < last; ++i)
    {
        walked += stepLength;
        q += r * stepLength;
        const float4 clip = mul(float4(q, 1.0), viewProjection);
        if (clip.w <= lens.x)
        {
            break; // behind the eye
        }
        const float2 uv = ScreenOf(clip);
        if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0 || clip.w >= SSR_FAR)
        {
            break; // off the screen or past the far plane: what it meets is not in the picture
        }
        const float front = SceneDepthAt(uv * size);
        const float behind = clip.w - front;
        // where the picture holds nothing (its depth the far plane) no ray meets a thing: read back, that depth comes out a hair under
        // SSR_FAR, and rays just short of the far plane "met" the open sky there, a row of dark dashes across the far sea
        const bool something = front < SSR_FAR * 0.999;
        const float late = smoothstep(0.75, 1.0, (float)i / (float)steps); // the last steps fade: no hard end of the reach
        if (something && behind > 0.0 && behind < SsrThickness(stepLength) + hidden)
        {
            const float3 b = RefineHit(before, q, stepLength, size);
            const float4 hc = mul(float4(b, 1.0), viewProjection);
            if (BehindPicture(hc, size) <= SsrInside(stepLength))
            {
                const float2 huv = ScreenOf(hc);
                return float4(huv, SsrEdgeFade(huv.x, huv.y) * (1.0 - late), length(b - p));
            }
            // the thing that hid the ray hides the place it went in as well; what this step stands in is farther than it: that is met
            if (hidden > 0.0 && front > cover + SsrThickness(stepLength))
            {
                return float4(uv, SsrEdgeFade(uv.x, uv.y) * (1.0 - late), length(q - p));
            }
        }
        // behind a thing it does not meet, the ray may already have gone into the wall that the thing hides: the wall is asked for from
        // the last point in front of everything, or it is missed and a line of sky lies in its image. No more than a few steps: a
        // rope or a post hides no more
        if (something && behind > 0.0 && hidden < SSR_HIDDEN * stepLength)
        {
            hidden += stepLength;
            cover = front;
        }
        else
        {
            before = q;
            hidden = 0.0;
        }
        stepLength *= grow;
    }
    return float4(0.0, 0.0, 0.0, 0.0);
}

// What of the picture that ray meets: rgb the colour of the picture there (in its air, before the exposure and the grade), a how much of it to take.
float4 MarchReflection(float3 p, float3 r)
{
    const float4 hit = MarchHit(p, r, SSR_STEPS, SSR_GROW);
    return hit.z > 0.0 ? float4(sceneColour.SampleLevel(sceneSampler, hit.xy, 0.0).rgb, hit.z) : float4(0.0, 0.0, 0.0, 0.0);
}

#define SEA_COAST_FOAM 0.6 // the foam of the storm's crests near the coast: a pale part of white (none by day, 6.6; the clear night has the glow)
#define SEA_FOAM_NEAR 3.0 // UNITS: metres from the coast: those crests are foam up to here ...
#define SEA_FOAM_FAR 8.0  // ... and none from here out, where SeaOpenCrests takes over
#define SEA_BREAKS_FROM 1.2 // UNITS: metres of water: over a bed this shallow those crests break and are foam ...
#define SEA_BREAKS_TO 2.2   // ... and over one this deep they pass whole: without it white patches ran over the harbour's basin toward the quay's upright wall
#define SEA_OPEN_LEE 8.0  // UNITS: metres from the coast: the crests of the storm's open sea begin here ...
#define SEA_OPEN_OUT 16.0 // ... and are whole from here
#define SEA_FOAM_CUT 0.7  // the crests' foam near the coast is drawn where SeaCrests is over this
#define SEA_TOWN_RIPPLES 0.3 // the part of the ripples' tilt the town's image in the sea takes (MarchReflection)
#define SEA_TOWN_FOOT 2.0 // ... of the ripples a footprint this many times the pixel's draws: a shorter one breaks a lantern into crumbs of a pixel or two
#define WATER_LAMP_BRIGHT 1.5      // a lamp's image at water_lamps 1, a part of the lamp's own light (its tint) per step
#define WATER_SAIL_BRIGHT 0.9      // the image of the lit sail at water_lamps 1 and its lamps whole, per step
#define WATER_SAIL_SHEEN 0.10      // the part of it that lies between the strokes
#define WATER_SAIL_CLOSE 0.16      // how much closer its strokes stand in its middle than a lamp's (seawaves.hlsli SeaStrokesMore)
#define WATER_SAIL_FAR 45.0        // UNITS: metres from the cloth: its image is gone
#define WATER_SAIL_COLOUR float3(1.0, 0.48, 0.13) // linear: the ochre cloth with the lamp behind it (tools/map/island/parts/stage.py CLOTH, made as bright as a light)
// The image of the lit sail of the festival's stage in the water at p, one broad light: the mirror ray meets the plane of the cloth, its place there is held inside the
// lit rectangle, and that point is mirrored as a lamp is (the representative point of an area light). So the image is as wide as the cloth; it breaks into the strokes of a
// lamp's, close in its middle and thinner toward the rim of the light. `rest`, `foot`: as for WaterLights.
float SailImage(float3 p, float3 n, float3 v, float2 variance, float soft, float2 rest, float4 foot)
{
    const float wide = length(sailAcross.xz);
    if (sailLight.x <= 0.0 || sailAcross.w <= 0.0 || wide <= 0.0)
    {
        return 0.0;
    }
    const float3 along = float3(sailAcross.x, 0.0, sailAcross.z) / wide;
    const float3 facing = float3(-along.z, 0.0, along.x);
    const float3 middle = sailLight.yzw - p;
    const float3 ray = reflect(-v, n);
    const float toward = dot(ray, facing);
    const float away = dot(middle, facing);
    // where the ray goes away from the cloth or runs along it, the point nearest to p takes its place
    const float3 hit = toward * away > 1.0e-3 ? ray * (away / toward) : middle - facing * away;
    const float3 off = hit - middle;
    const float2 place = clamp(float2(dot(off, along) / wide, off.y / sailAcross.w), -1.0, 1.0);
    const float3 at = middle + along * (place.x * wide) + float3(0.0, place.y * sailAcross.w, 0.0);
    const float metres = length(at);
    const float glass = WATER_LAMP_GLASS / metres;
    const float spread = 0.125 * glass * glass;
    const float image = sailLight.x * saturate(1.0 - metres / WATER_SAIL_FAR) * WaterImage(n, v, at / metres, variance + float2(spread, spread), soft);
    if (image <= 0.0)
    {
        return 0.0;
    }
    const float lit = exp(-1.4 * dot(place, place)); // the light of the cloth there, 1 in its middle
    const float strokes = SeaStrokesMore(rest.x, rest.y, time, foot, WATER_SAIL_CLOSE * lit);
    return image * lerp(WATER_SAIL_SHEEN * lit, 0.4 + 0.6 * lit, strokes);
}

// The light of the lighthouse's beam on a lying piece of the sea at p (scene/Clockwork.h BeamLight): a cone. The two lamps that reach over WATER_BEAM_REACH are
// marks on its middle, the farther one twice as far from the lens as the nearer, so the lens is found from them. The sea is lit where the cone comes down on it,
// a long streak in line with the drawn beam, and a little under the way there. Marks and no constants of its own: the water costs nothing more while no beam is
// lit. They are moving lamps, and those are the first of the batch (render/Lights.h SelectLamps): six are looked at, however many burn.
#define WATER_BEAM_REACH 500.0 // UNITS: metres
#define WATER_BEAM_LIGHT 30.0  // in the middle of the cone, before the air takes its part
#define WATER_BEAM_OPENS 0.075 // half its width for each metre from the lens. KEEP IN SYNC by eye: scene/Clockwork.h kBeamOpens
#define WATER_BEAM_SPILL 0.07  // of it, on the sea right under the beam, however high it passes: the rain throws it down. TUNE
#define WATER_BEAM_AIR 500.0   // UNITS: metres
#define WATER_BEAM_BODY 0.010  // what the body of the water gives back of it: a soft pool, no more, or it hangs on it as an orange mist; the foam glints
#define WATER_BEAM_FOAM 1.5
float3 WaterBeam(float3 p)
{
    float4 marks[2] = {float4(0.0, 0.0, 0.0, 0.0), float4(0.0, 0.0, 0.0, 0.0)};
    float3 tint = float3(0.0, 0.0, 0.0);
    int found = 0;
    const int count = min(LitLampCount(), 6);
    [unroll(6)]
    for (int i = 0; i < 6; ++i)
    {
        if (i < count && lampPos[i].w > WATER_BEAM_REACH)
        {
            marks[found > 0 ? 1 : 0] = lampPos[i];
            tint = lampTint[i].xyz;
            ++found;
        }
    }
    if (found < 2)
    {
        return float3(0.0, 0.0, 0.0);
    }
    const bool first = marks[0].y > marks[1].y; // the beam goes down: the nearer mark is the higher one
    const float3 nearer = first ? marks[0].xyz : marks[1].xyz;
    const float3 between = (first ? marks[1].xyz : marks[0].xyz) - nearer;
    const float3 fromLens = p - (nearer - between);
    const float3 along = normalize(between);
    const float ahead = max(dot(fromLens, along), 0.0);
    const float halfWide = 1.0 + WATER_BEAM_OPENS * ahead;
    const float off = length(fromLens - along * ahead) / halfWide;
    const float beside = abs(fromLens.x * along.z - fromLens.z * along.x) / (3.0 * halfWide);
    const float cone = exp(-off * off) + WATER_BEAM_SPILL * exp(-beside * beside);
    return tint / max(max(tint.r, tint.g), 1.0e-4) * (WATER_BEAM_LIGHT * cone * exp(-ahead / WATER_BEAM_AIR) * saturate(ahead - 1.0));
}

// The lights the water at p mirrors (reflect.hlsli WaterSpecular, DESIGN 6.6): the sun or the moon and the lit lamps,
// each in the same microfacet lobe of the slope variance `variance` along and across the view (the sun's disc and a lamp's glass
// widen it a little, alike on both axes), painted in GlintSteps; a lamp's image only in the strokes of the sea (seawaves.hlsli
// SeaStrokes at the place at rest `rest`, `foot` the pixel's SeaFootprint). `n` is the normal with the ripples a pixel draws, `footprint` the
// pixel's width on the water in metres (the steps' soft edge, GlintSoft).
float3 WaterLights(float3 p, float3 n, float3 v, float3 l, float2 variance, float footprint, float2 rest, float4 foot)
{
    const float soft = GlintSoft(footprint);
    // under cloud there is no image of the moon: the sky of the rain has no moon disc (RainGlint)
    const float disc = 0.5 * WATER_SUN_SPREAD;
    float3 glow = lightColor * (WaterImage(n, v, l, variance + float2(disc, disc), soft) * waterGlow.x * RainGlint(styleMore.w));
    if (waterGlow.y > 0.0)
    {
        // each lit lamp near enough, fading out to four times its own reach
        float3 lamps = float3(0.0, 0.0, 0.0);
        const int count = LitLampCount();
        [loop]
        for (int i = 0; i < count; ++i)
        {
            const float3 toLamp = lampPos[i].xyz - p;
            const float metres = length(toLamp);
            const float reach = saturate(1.0 - metres / (lampPos[i].w * 4.0));
            if (reach > 0.0)
            {
                const float glass = WATER_LAMP_GLASS / metres;
                const float spread = 0.125 * glass * glass;
                // a lamp going out: its image is far over the white of the screen, and falling as its light it stood there whole until
                // the lamp was dark. The square of what is left (w) more brings it down with the glass
                const float left = lampTint[i].w * lampTint[i].w;
                lamps += lampTint[i].xyz * (left * reach * WaterImage(n, v, toLamp / metres, variance + float2(spread, spread), soft));
            }
        }
        if (lamps.r > 0.0)
        {
            lamps *= SeaStrokes(rest.x, rest.y, time, foot);
        }
        glow += (lamps * WATER_LAMP_BRIGHT + WATER_SAIL_COLOUR * (WATER_SAIL_BRIGHT * SailImage(p, n, v, variance, soft, rest, foot))) * waterGlow.y;
    }
    return glow;
}

// The energy of the glowing sea at the place `place` (metres, x and z; render/SeaEnergy.h): the texture at t19 over the map of the
// shore, filtered; 0 off the map (open sea, where nothing stamps).
float SeaEnergyAt(float2 place)
{
    const float2 uv = (place - shoreMap.xy) * shoreMap.zw;
    return all(uv >= 0.0) && all(uv <= 1.0) ? seaEnergyMap.SampleLevel(sceneSampler, uv, 0.0) : 0.0;
}

#define SEA_HIT_PIECE 0.6 // UNITS: metres: the pieces of a waterline that a crest wets and leaves dark
// The flash where the last crest of the swell met something standing in the water at the place at rest `rest`, `metres` from the coast,
// under `shallow` metres of water (seaglow.hlsli SeaHit): none on the coast itself, which has its breakers.
float SeaHitAt(float2 rest, float metres, float shallow)
{
    const float4 swell = SeaWaveOf(0, seaParams.y, seaParams.z, seaParams.w);
    const float phase = SeaPhase(swell, rest.x, rest.y, time);
    const float omega = sqrt(SEA_GRAVITY * swell.z);
    const float since = frac((1.5707963 - phase) / 6.2831853) * 6.2831853 / omega; // the phase falls with the time: back to the crest
    const float luck = SeaLuck(rest.x, rest.y, SeaCrestIndex(phase + omega * since));
    // each crest wets a hull in some places and leaves others dark: an even row of flashes along the waterline reads as a stripe
    const float touch = smoothstep(0.35, 0.65, CloudNoise(rest.x / SEA_HIT_PIECE + luck * 3.0, rest.y / SEA_HIT_PIECE - luck * 5.0));
    return SeaHit(shallow, since, luck, seaEnergy.x) * touch * smoothstep(0.5, 1.5, metres);
}

// The glow of the sea from inside (seaglow.hlsli, DESIGN 6.6) at the place at rest `rest`, seen along v, `footprint` metres a pixel,
// `metres` from the coast, over `shallow` metres of water above what stands in it (the depth behind the water): the energy there with
// the grain of its sparkles, the energy read under the surface along the view (it slides against the surface as the eye moves: a glow
// in the water, not on it), the flash where the last crest of the swell met a post or a hull (SeaHitAt), and the crests that spill
// off the coast (SeaRollers) and on the open sea (SeaCaps); for a low eye the light near the coast gathered into the patches of
// flat water (SeaDashes, `foot` the pixel's SeaFootprint; SeaFromAbove); fainter `away` metres from the eye (SeaGlowAway).
float3 SeaGlowAt(float2 rest, float3 v, float footprint, float metres, float shallow, float away, float4 foot)
{
    const float lean = 1.0 / max(v.y, 0.2); // metres along the water a metre down, as a part of v's own
    const float2 down = -v.xz * lean * SEA_UNDER_DEPTH;
    const float under = 0.65 * SeaEnergyAt(rest + down) + 0.35 * SeaEnergyAt(rest + down * 2.0);
    const float hit = SeaHitAt(rest, metres, shallow);
    const float high = SeaFromAbove(v.y * away);
    const float caps = SeaCaps(rest.x, rest.y, metres, time, seaParams.y, seaParams.z, seaParams.w, seaEnergy.x, foot.w);
    float energy = SeaEnergyAt(rest) + hit + SeaRollers(rest.x, rest.y, metres, time, seaEnergy.x, foot.w, high);
    if (energy > 0.0)
    {
        energy *= SeaStrokeShare(SeaDashes(rest.x, rest.y, time, foot), metres, high);
    }
    energy += caps;
    return SeaGlowLight(energy * seaEnergy.y, SeaGrain(rest.x, rest.y, time, footprint), under * seaEnergy.y, seaGlow.rgb) * SeaGlowAway(away, high);
}

// The light the glowing sea throws on a face at p (normal n) just over the water (seaglow.hlsli SeaSpill): the energy of the water in
// front of it, with the flash where a crest meets the post or the hull the face belongs to (SeaHitAt, the water there touching it),
// in the colour of the glow's body. None without glow.
float3 SeaSpillAt(float3 p, float3 n)
{
    if (dot(seaGlow.rgb, float3(1.0, 1.0, 1.0)) <= 0.0)
    {
        return float3(0.0, 0.0, 0.0);
    }
    const float above = p.y - waterGlow.w;
    if (above > SEA_SPILL_RISE * 5.0)
    {
        return float3(0.0, 0.0, 0.0);
    }
    const float2 front = p.xz + n.xz * SEA_SPILL_REACH;
    const float metres = seaGlow.w > 0.0 ? shoreDistance.SampleLevel(sceneSampler, (front - shoreMap.xy) * shoreMap.zw, 0.0).x * seaGlow.w
                                         : SEA_COAST_REACH * 2.0;
    const float energy = (SeaEnergyAt(front) + SEA_SPILL_HIT * SeaHitAt(p.xz, metres, 0.0)) * seaEnergy.y;
    return kSeaGlowCyan * (max(seaGlow.r, max(seaGlow.g, seaGlow.b)) * SeaSpill(energy, above, n.y));
}

#define SEA_NO_BED 1.0e4 // UNITS: metres: the depth of water taken where nothing lies behind the sea (the far plane, the far sea)

// What the map of the shore says of the place at rest `rest`: x the metres from the coast (open sea without a map), y and z the
// gradient of that distance over a metre each way, the way out to sea at a right angle to the coast's fronts; w the metres from the
// island without its mole, which the white foam goes by.
float4 SeaCoastAt(float2 rest)
{
    if (seaGlow.w <= 0.0)
    {
        return float4(SEA_COAST_REACH * 2.0, 0.0, 0.0, SEA_COAST_REACH * 2.0);
    }
    const float2 uv = (rest - shoreMap.xy) * shoreMap.zw;
    const float2 metres = shoreDistance.SampleLevel(sceneSampler, uv, 0.0) * seaGlow.w;
    return float4(metres.x, shoreDistance.SampleLevel(sceneSampler, uv + float2(shoreMap.z, 0.0), 0.0).x * seaGlow.w - metres.x,
                  shoreDistance.SampleLevel(sceneSampler, uv + float2(0.0, shoreMap.w), 0.0).x * seaGlow.w - metres.x, metres.y);
}

// What lies under and beside a pixel of the sea.
struct SeaShore
{
    float4 coast; // SeaCoastAt
    float depth;  // UNITS: metres: the water down to the bed (SEA_NO_BED: nothing lies behind it)
    float3 bed;   // the light of the bed, from the copy of the picture
    float foam;   // 0 .. 1: the white foam of the shore, the crests near it and the surge
};

// The sky the sea mirrors at a pixel of the normal n, seen along v; `variance` the slopes the pixel leaves out, `strength` the ripples. The sea is
// a mirror of the whole sky (the clouds, the banks). Seen at a grazing angle only the facets that lean toward the eye show, so the rough sea mirrors
// the sky about two of its slopes' spreads along the view over the horizon (SeaMirrorLift); a wave cannot turn the ray under it.
float3 SeaSkyImage(float3 n, float3 v, float2 variance, float strength, float4 foot)
{
    const float3 r = reflect(-v, n);
    const float3 mirrored = normalize(float3(r.x, max(r.y, SeaMirrorLift(variance.x)), r.z));
    // the ripples the pixel cannot draw spread the rays it mirrors across the view: the map of the sky is read at the level of that
    // spread. Near, all of them are drawn and the level is 0: the clouds keep their cuts, broken by the ripples from pixel to pixel.
    // The capillary waves, never drawn anywhere, are left out of it: they would blur the near mirror too
    const float ripplesLeft = max(variance.y - SeaCapillaryVariance(strength, waterGlow.z, foot).y, 0.0);
    return SkyMapAt(mirrored, SeaMirrorSpread(ripplesLeft));
}

// The town the sea mirrors at p (MarchReflection: rgb its colour, a how much of it), `waves` the slope of the swell without the ripples. It is one ray
// a pixel through the copy of the picture: a ray turned by the whole ripples, a few pixels long, lands on a thin bar of the town one pixel and
// beside it the next, and draws dark outlines; without them a lit window is mirrored as one unbroken stripe. A part of their tilt breaks the
// stripe and keeps the bars whole.
float4 SeaTownImage(float3 p, float3 v, float2 waves, float strength, float4 foot)
{
    const float2 tilt = waves + SEA_TOWN_RIPPLES * SeaRipples(p.x, p.z, time, strength, waterGlow.z, float4(foot.xy, foot.zw * SEA_TOWN_FOOT));
    return MarchReflection(p, reflect(-v, normalize(float3(-tilt.x, 1.0, -tilt.y))));
}

// The pixel of the sea (DESIGN 6.6) at p, its place at rest `rest`, seen along v (unit, toward the eye) with l toward the sun or the
// moon; one function for the grid (WaterPS) and the far sea past it (shaders/models.hlsl PSSky), so where the grid ends the two give
// the same colour. In this order: the normal (the swell, the waves of the coast and the ripples a pixel draws) and the slope variance
// it leaves out (seawaves.hlsli SeaSlopeVariance); what it mirrors (the sky and, where `town`, the town by the Fresnel of that
// roughness; the sun, the moon and the lamps in one microfacet lobe: WaterLights); what comes up out of it (its own colour by the
// view and the bed through the water over it: reflect.hlsli SeaUp); the foam of the shore and the broken water of
// the storm night, or the glow; the fog last, into the sea's own deep colour, so it meets the sky in a hard horizon. `viewPixel` is the
// size of a pixel on the sphere of rays, `pixel` SV_Position.xy (the noise of the shafts).
float3 SeaShade(float3 p, float2 rest, float3 v, float3 l, float viewPixel, float2 pixel, SeaShore shore, bool town)
{
    const float away = length(p - eye);
    const float footprint = viewPixel * away; // across the view
    const float4 foot = SeaFootprint(v, footprint);
    const float metres = shore.coast.x;
    const float3 swell = SeaSwellNormal(rest.x, rest.y, time, seaParams.y, seaParams.z, seaParams.w, foot);
    const float strength = seaParams.x * SeaShelter(metres); // the ripples, calmer in the lee of the coast
    const float2 ripples = SeaRipples(p.x, p.z, time, strength, waterGlow.z, foot);
    const float2 surge = SurgeSlope(rest.x, rest.y, seaEnergy.z);
    const float mirror = SurgeMirror(rest.x, rest.y, seaEnergy.z, surge); // of the town and of its lamps
    const float2 waves = -swell.xz / swell.y + shore.coast.yz * SeaCoastSlope(metres, time, seaParams.y) + surge;
    const float2 slope = waves + ripples;
    const float3 n = normalize(float3(-slope.x, 1.0, -slope.y));
    const float2 variance = SeaSlopeVariance(strength, waterGlow.z, seaParams.y, seaParams.z, seaParams.w, foot);
    float3 inside = float3(0.0, 0.0, 0.0); // the glow of the sea from inside: the glowing night only
    float white = shore.foam; // the foam of the shore with the broken water of the open sea
    if (dot(seaGlow.rgb, float3(1.0, 1.0, 1.0)) > 0.0)
    {
        inside = SeaGlowAt(rest, v, footprint, metres, shore.depth, away, foot);
    }
    else if (seaDeep.w > 0.0)
    {
        const float2 way = float2(sin(seaParams.w), cos(seaParams.w));
        const float open = max(SeaOpenCrests(rest, away, foot.w, time, way, seaDeep.w), SeaOpenSpray(rest, away, foot.w, time, way, seaDeep.w));
        white = max(white, smoothstep(SEA_OPEN_LEE, SEA_OPEN_OUT, shore.coast.w) * open);
    }
    // over the roughness the mirror is a little less at the horizon
    const float fresnel = WaterFresnelRough(saturate(dot(n, v)), variance.x + variance.y);
    float3 skyColour = SeaSkyImage(n, v, variance, strength, foot);
    float4 image = float4(0.0, 0.0, 0.0, 0.0);
    if (town)
    {
        image = SeaTownImage(p, v, waves, strength, foot);
        image.a *= mirror; // the part of it alone: its colour is multiplied by that part below
        skyColour *= 1.0 - image.a; // that part of the mirror holds the town instead of the sky (added after the deep of the far sea)
    }
    // far out the sea is one flat deep colour to a hard horizon (6.6): sea_deep is its colour on the screen with the air before it, so
    // the fog of the land is not laid over it. The foam and the glow lie on the water and fade by rules of their own
    const float far = SeaFar(away);
    float3 colour = lerp(SeaUp(SeaBody(seaShallow.rgb, seaDeep.rgb, v.y), shore.bed, shore.depth, v.y), skyColour, fresnel) +
                    mirror * WaterLights(p, n, v, l, variance, footprint, rest, foot);
    const float3 beam = WaterBeam(p);
    colour = lerp(colour, seaDeep.rgb, far) + beam * WATER_BEAM_BODY;
    const float3 foamColour = (skyUp * ambient + lightColor * 0.8 + WATER_BEAM_FOAM * beam) * (0.95 * seaShallow.w); // a lying face's sky light
    const float foam = saturate(white);
    colour = lerp(colour, foamColour, foam) + inside;
    const float3 shafts = LightShafts((p - eye) / max(away, 1.0e-4), away, pixel) * (1.0 - far);
    // the reflected town is a piece of the same picture before the grade, so it is added as it is and graded once with the water
    return colour + shafts + image.rgb * (image.a * fresnel * (1.0 - foam) * (1.0 - far));
}

// The pixel of the sea's grid: it reads the depth of its water and its bed from the copy of the picture and the depth, draws the foam
// of its shore (both need the depth's change over a pixel) and is shaded by SeaShade, whole: what lies behind it is in its body.
float4 WaterPS(VSOut input, float3 l, float3 v, float viewPixel)
{
    const float3 p = input.worldPosition;
    const float2 pixel = input.position.xy;
    // its place at rest (VSMain), the depth of the water from the copy of the depth under it (the distance along the view
    // turned into metres straight down; nothing behind it, the far plane: no bed), the foam of the shore, then SeaShade
    const float2 rest = input.colourUv;
    const float surge = SurgeHeight(rest.x, rest.y, seaEnergy.z);
    SeaShore shore;
    shore.coast = SeaCoastAt(rest);
    const float behind = SceneDepthAt(pixel);
    const float through = (behind - SsrLinearDepth(input.position.z, lens.x)) / max(dot(-v, skyForward.xyz), 0.1); // the metres of water along the view
    // the still sea goes by the metres straight down; the surge stands up like a wall, and a level view into it has none of those: the ferry
    // behind it showed through metres of water
    shore.depth = behind >= SSR_FAR * 0.999 ? SEA_NO_BED : through * lerp(v.y, 1.0, saturate(surge));
    shore.depth = SurgeMurk(shore.depth, surge);
    shore.bed = sceneColour.Load(int3(pixel, 0)).rgb;
    shore.foam = 0.0;
    if (dot(seaGlow.rgb, float3(1.0, 1.0, 1.0)) <= 0.0)
    {
        // the foam of the shore (ShoreFoam); on a calm sea a thinner band
        const float wobble = CloudNoise(p.x * 1.3 + time * 0.15, p.z * 1.3);
        shore.foam = ShoreFoam(shore.depth, wobble, time, fwidth(shore.depth)) * (0.4 + 0.6 * saturate(seaParams.x));
        // the crests near the coast foam where the set has broken water (sea_crests: the storm). WHY not by day: on the calm harbour the hard
        // cut drew white patches that came and went within half a second, and the day's foam is the line of the shore alone (6.6)
        if (seaDeep.w > 0.0)
        {
            const float crest = SeaCrests(rest.x, rest.y, shore.coast.w, time, seaParams.y, seaParams.z, seaParams.w, viewPixel * length(p - eye));
            const float near = crest * (1.0 - smoothstep(SEA_FOAM_NEAR, SEA_FOAM_FAR, shore.coast.w)) * (1.0 - smoothstep(SEA_BREAKS_FROM, SEA_BREAKS_TO, shore.depth));
            const float dry = 1.0 - saturate(surge); // the line of the old coast lies under the surge
            shore.foam = max(shore.foam, dry * SEA_COAST_FOAM * AAStep(SEA_FOAM_CUT, near, max(fwidth(near), 1.0e-4)));
            shore.foam = ShoreFroth(shore.foam, p.x, p.z, time);
        }
    }
    shore.foam = max(shore.foam, SurgeFoam(rest.x, rest.y, seaEnergy.z));
    return float4(SeaShade(p, rest, v, l, viewPixel, pixel, shore, true), saturate(input.knobs.w));
}

#endif
