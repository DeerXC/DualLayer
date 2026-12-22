// water.hlsli - the water (knobs.x from 2 on, src/scene/SceneData.h kMatWater ..; docs/DESIGN.md 6.6): the waves of still water (a sum
//               of travelling sines that turn the normal; the sea's swell and ripples are in seawaves.hlsli), the walk of the reflected
//               ray through the copy of the picture (MarchReflection, the arithmetic in shaders/reflect.hlsli), the lights the water
//               mirrors (WaterLights), the pixel of the sea (SeaShade: the grid's and the far sea's, PSSky) and the pixel of the water
//               itself (WaterPS, called by PSMain). Part of
//               shaders/models.hlsl, which includes it after the copy of the picture (t3, t4, s1: sceneColour, SceneDepthAt), cbuffer
//               Object and struct VSOut.
// Needs:        shaders/lighting.hlsli, rain.hlsli, frame.hlsli, sky.hlsli, reflect.hlsli, scenelight.hlsli, atmosphere.hlsli,
//               seawaves.hlsli and seaglow.hlsli first.
#ifndef DL_WATER_HLSLI
#define DL_WATER_HLSLI

float Hash1(float2 p)
{
    return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453);
}

// one travelling wave, added into slope: its height is a sine along its direction, so its slope there is the cosine
void Wave(float2 p, float2 dir, float frequency, float speed, float amplitude, inout float2 slope)
{
    const float phase = dot(dir, p) * frequency + time * speed;
    slope += dir * (amplitude * frequency * cos(phase));
}

// the slope of the surface of water at p (metres): four waves; `scale` stretches them (the sea: long swells), `strength` tilts them
float2 Waves(float2 p, float scale, float strength)
{
    float2 slope = float2(0.0, 0.0);
    const float2 q = p / scale;
    Wave(q, float2(0.96, 0.28), 1.0, 1.1, 1.0, slope);
    Wave(q, float2(-0.37, 0.93), 1.9, 1.7, 0.5, slope);
    Wave(q, float2(0.66, -0.75), 3.3, 2.4, 0.25, slope);
    Wave(q, float2(-0.98, -0.2), 5.7, 3.1, 0.12, slope);
    return slope * (strength / 1.87);
}

// What of the picture the ray from the water at p in the direction r (unit) meets (reflect.hlsli): rgb the colour of the picture there
// (already finished: exposed, graded, as on the screen), a how much of it to take (0 where the ray meets nothing on the screen).
float4 MarchReflection(float3 p, float3 r)
{
    if (r.y <= 0.0)
    {
        return float4(0.0, 0.0, 0.0, 0.0); // a ray into the water: it meets nothing of the town
    }
    float width;
    float height;
    sceneDepth.GetDimensions(width, height);
    float3 before = p; // the last point in front of the picture
    float3 q = p;
    float stepLength = SSR_FIRST;
    for (int i = 0; i < SSR_STEPS; ++i)
    {
        q += r * stepLength;
        const float4 clip = mul(float4(q, 1.0), viewProjection);
        if (clip.w <= SSR_NEAR)
        {
            break; // behind the eye
        }
        const float2 uv = clip.xy / clip.w * float2(0.5, -0.5) + float2(0.5, 0.5);
        if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0 || clip.w >= SSR_FAR)
        {
            break; // off the screen or past the far plane: what it meets is not in the picture
        }
        const float front = SceneDepthAt(uv * float2(width, height));
        const float behind = clip.w - front;
        if (behind > 0.0 && behind < SsrThickness(stepLength))
        {
            // in: halve between the last point in front and this one to find where it went in
            float3 a = before;
            float3 b = q;
            for (int k = 0; k < SSR_REFINE; ++k)
            {
                const float3 m = (a + b) * 0.5;
                const float4 mc = mul(float4(m, 1.0), viewProjection);
                const float2 muv = mc.xy / mc.w * float2(0.5, -0.5) + float2(0.5, 0.5);
                // saturate keeps the read on the screen (the step's own read needs no guard: its uv was checked above); the two map
                // a place to a pixel a little differently (width or width - 1), and making them one would move the picture
                const float mFront = SceneDepthAt(saturate(muv) * float2(width - 1.0, height - 1.0));
                if (mc.w > mFront)
                {
                    b = m;
                }
                else
                {
                    a = m;
                }
            }
            const float4 hc = mul(float4(b, 1.0), viewProjection);
            const float2 huv = hc.xy / hc.w * float2(0.5, -0.5) + float2(0.5, 0.5);
            const float3 seen = sceneColour.SampleLevel(sceneSampler, huv, 0.0).rgb;
            const float late = smoothstep(0.75, 1.0, (float)i / (float)SSR_STEPS); // the last steps fade: no hard end of the reach
            return float4(seen, SsrEdgeFade(huv.x, huv.y) * (1.0 - late));
        }
        before = q;
        stepLength *= SSR_GROW;
    }
    return float4(0.0, 0.0, 0.0, 0.0);
}

#define SEA_DAY_FOAM 0.6  // the foam of the crests by day: a pale part of white (the clear night has the glow instead)
#define SEA_FOAM_NEAR 3.0 // UNITS: metres from the coast: the crests by day are foam up to here ...
#define SEA_FOAM_FAR 8.0  // ... and none from here out: the open sea by day has no white crests (6.6)
#define SEA_FOAM_CUT 0.7  // the crests' foam by day is drawn where SeaCrests is over this
#define SEA_TOWN_RIPPLES 0.3 // the part of the ripples' tilt the town's image in the sea takes (MarchReflection)
#define WATER_STILL_VARIANCE 0.003 // the slope variance of the canal, a pool or a fall over both axes (reflect.hlsli WaterSpecular)
#define WATER_LAMP_BRIGHT 1.5      // a lamp's image at water_lamps 1, a part of the lamp's own light (its tint) per step
// The lights the water at p mirrors (reflect.hlsli WaterSpecular, DESIGN 6.6): the sun or the moon and, on lying water, the lit lamps,
// each in the same microfacet lobe of the slope variance `variance` along and across the view (the sun's disc and a lamp's glass
// widen it a little, alike on both axes), painted in GlintSteps. `n` is the normal with the ripples a pixel draws, `footprint` the
// pixel's width on the water in metres (the steps' soft edge, GlintSoft).
float3 WaterLights(float3 p, float3 n, float3 v, float3 l, float2 variance, bool lying, float footprint)
{
    const float soft = GlintSoft(footprint);
    // under cloud there is no image of the moon: the sky of the rain has no moon disc (RainGlint)
    const float disc = 0.5 * WATER_SUN_SPREAD;
    float3 glow = lightColor * (WaterImage(n, v, l, variance + float2(disc, disc), soft) * waterGlow.x * RainGlint(styleMore.w));
    if (lying && waterGlow.y > 0.0)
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
                lamps += lampTint[i].xyz * (reach * WaterImage(n, v, toLamp / metres, variance + float2(spread, spread), soft));
            }
        }
        glow += lamps * (WATER_LAMP_BRIGHT * waterGlow.y);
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

// The flash where the last crest of the swell met something standing in the water at the place at rest `rest`, `metres` from the coast,
// under `shallow` metres of water (seaglow.hlsli SeaHit): none on the coast itself, which has its breakers.
float SeaHitAt(float2 rest, float metres, float shallow)
{
    const float4 swell = SeaWaveOf(0, seaParams.y, seaParams.z, seaParams.w);
    const float phase = SeaPhase(swell, rest.x, rest.y, time);
    const float omega = sqrt(SEA_GRAVITY * swell.z);
    const float since = frac((1.5707963 - phase) / 6.2831853) * 6.2831853 / omega; // the phase falls with the time: back to the crest
    const float luck = SeaLuck(rest.x, rest.y, SeaCrestIndex(phase + omega * since));
    return SeaHit(shallow, since, luck, seaEnergy.x) * smoothstep(0.5, 1.5, metres);
}

// The glow of the sea from inside (seaglow.hlsli, DESIGN 6.6) at the place at rest `rest`, seen along v, `footprint` metres a pixel,
// `metres` from the coast, over `shallow` metres of water above what stands in it (the depth behind the water): the energy there with
// the grain of its sparkles, the energy read under the surface along the view (it slides against the surface as the eye moves: a glow
// in the water, not on it), the flash where the last crest of the swell met a post or a hull (SeaHitAt), and the rare crests breaking
// on the open sea (SeaCaps); fainter `away` metres from the eye (SeaGlowAway).
float3 SeaGlowAt(float2 rest, float3 v, float footprint, float metres, float shallow, float away)
{
    const float lean = 1.0 / max(v.y, 0.2); // metres along the water a metre down, as a part of v's own
    const float2 down = -v.xz * lean * SEA_UNDER_DEPTH;
    const float under = 0.65 * SeaEnergyAt(rest + down) + 0.35 * SeaEnergyAt(rest + down * 2.0);
    const float hit = SeaHitAt(rest, metres, shallow);
    const float caps = SeaCaps(rest.x, rest.y, metres, time, seaParams.y, seaParams.z, seaParams.w, seaEnergy.x, footprint);
    const float energy = SeaEnergyAt(rest) + hit + caps;
    return SeaGlowLight(energy, SeaGrain(rest.x, rest.y, time, footprint), under, seaGlow.rgb) * SeaGlowAway(away);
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
    const float metres = seaGlow.w > 0.0 ? shoreDistance.SampleLevel(sceneSampler, (front - shoreMap.xy) * shoreMap.zw, 0.0) * seaGlow.w
                                         : SEA_COAST_REACH * 2.0;
    const float energy = SeaEnergyAt(front) + SEA_SPILL_HIT * SeaHitAt(p.xz, metres, 0.0);
    return kSeaGlowCyan * (max(seaGlow.r, max(seaGlow.g, seaGlow.b)) * SeaSpill(energy, above, n.y));
}

#define SEA_NO_BED 1.0e4 // UNITS: metres: the depth of water taken where nothing lies behind the sea (the far plane, the far sea)

// What the map of the shore says of the place at rest `rest`: x the metres from the coast (open sea without a map), y and z the
// gradient of that distance over a metre each way, the way out to sea at a right angle to the coast's fronts.
float3 SeaCoastAt(float2 rest)
{
    if (seaGlow.w <= 0.0)
    {
        return float3(SEA_COAST_REACH * 2.0, 0.0, 0.0);
    }
    const float2 uv = (rest - shoreMap.xy) * shoreMap.zw;
    const float metres = shoreDistance.SampleLevel(sceneSampler, uv, 0.0) * seaGlow.w;
    return float3(metres, shoreDistance.SampleLevel(sceneSampler, uv + float2(shoreMap.z, 0.0), 0.0) * seaGlow.w - metres,
                  shoreDistance.SampleLevel(sceneSampler, uv + float2(0.0, shoreMap.w), 0.0) * seaGlow.w - metres);
}

#define SEA_MIRROR_TAPS_FROM 3.0 // the mirrored rays spread this many times the ray's step to the next pixel or more: four rays
// The sky the sea mirrors along `mirrored` (unit, held over the horizon by SeaMirrorLift) for facets of the slope variance `variance`
// along and across the view, `viewPixel` the size of a pixel on the sphere of rays. The facets spread the rays a pixel mirrors across
// the view by twice their deviation (SeaMirrorSpread). Near, the drawn ripples turn the ray from pixel to pixel by more than that, the
// neighbouring pixels sample the spread between them, and one ray is enough. Far out the drawn normal hardly changes and the lift holds
// the ray at one height down a whole column: one ray mirrors each hard cut of the clouds (the toon steps of 6.3) as a block with
// upright sides, a hundred pixels and more across. There the mirror is the mean of four rays over the lobe: across it, and over and
// under the lifted height by a quarter of the lift.
float3 SeaMirrorSky(float3 mirrored, float2 variance, float viewPixel)
{
    const float spread = SeaMirrorSpread(variance.y);
    if (spread < SEA_MIRROR_TAPS_FROM * length(fwidth(mirrored)))
    {
        return SkyContent(mirrored, viewPixel, SKY_CLOUD_STEPS_SEA);
    }
    const float3 side = normalize(float3(-mirrored.z, 0.0, mirrored.x));
    const float rise = 0.25 * SeaMirrorLift(variance.x);
    float3 sum = float3(0.0, 0.0, 0.0);
    [unroll]
    for (int i = 0; i < 4; ++i)
    {
        const float across = ((float)i - 1.5) * 0.25 * spread; // -0.375 .. 0.375 of the spread
        const float up = (i % 2 == 0) ? rise : -rise;
        sum += SkyContent(normalize(mirrored + side * across + float3(0.0, up, 0.0)), viewPixel, SKY_CLOUD_STEPS_SEA);
    }
    return 0.25 * sum;
}

// The pixel of the sea (DESIGN 6.6) at p, its place at rest `rest`, seen along v (unit, toward the eye) with l toward the sun or the
// moon; one function for the grid (WaterPS) and the far sea past it (shaders/models.hlsl PSSky), so where the grid ends the two give
// the same colour. In this order: the normal (the swell, the waves of the coast and the ripples a pixel draws) and the slope variance
// it leaves out (seawaves.hlsli SeaSlopeVariance); what it mirrors (the sky and, where `town`, the town by the Fresnel of that
// roughness; the sun, the moon and the lamps in one microfacet lobe: WaterLights); what comes up out of it (its own colour by the
// view and the bed `bed` through `depth` metres of water: reflect.hlsli SeaUp); the foam `shore` of the shore and the broken water of
// the storm night, or the glow; the fog last, into the sea's own deep colour, so it meets the sky in a hard horizon. `viewPixel` is the
// size of a pixel on the sphere of rays, `coast` SeaCoastAt, `pixel` SV_Position.xy (the noise of the shafts).
float3 SeaShade(float3 p, float2 rest, float3 v, float3 l, float viewPixel, float2 pixel, float3 coast, float depth, float3 bed,
                float shore, bool town)
{
    const float away = length(p - eye);
    const float footprint = viewPixel * away; // across the view
    const float4 foot = SeaFootprint(v, footprint);
    const float metres = coast.x;
    const float3 swell = SeaSwellNormal(rest.x, rest.y, time, seaParams.y, seaParams.z, seaParams.w, foot);
    const float strength = seaParams.x * SeaShelter(metres); // the ripples, calmer in the lee of the coast
    const float2 ripples = SeaRipples(p.x, p.z, time, strength, waterGlow.z, foot);
    const float2 waves = -swell.xz / swell.y + coast.yz * SeaCoastSlope(metres, time, seaParams.y);
    const float2 slope = waves + ripples;
    const float3 n = normalize(float3(-slope.x, 1.0, -slope.y));
    const float2 variance = SeaSlopeVariance(strength, waterGlow.z, seaParams.y, seaParams.z, seaParams.w, foot);
    float3 inside = float3(0.0, 0.0, 0.0); // the glow of the sea from inside: the glowing night only
    if (dot(seaGlow.rgb, float3(1.0, 1.0, 1.0)) > 0.0)
    {
        inside = SeaGlowAt(rest, v, footprint, metres, depth, away);
    }
    else if (seaDeep.w > 0.0)
    {
        shore = max(shore, smoothstep(SEA_FOAM_NEAR, SEA_FOAM_FAR, metres) * SeaOpenCrests(rest, away, foot.w, time, seaDeep.w));
    }
    // the sea is a mirror of the whole sky (SkyContent: the clouds, the banks, the stars). Seen at a grazing angle only the facets that
    // lean toward the eye show, so the rough sea mirrors the sky about two of its slopes' spreads along the view over the horizon
    // (SeaMirrorLift); a wave cannot turn the ray under it. Over the roughness the mirror is a little less at the horizon
    const float fresnel = WaterFresnelRough(saturate(dot(n, v)), variance.x + variance.y);
    const float3 r = reflect(-v, n);
    const float3 mirrored = normalize(float3(r.x, max(r.y, SeaMirrorLift(variance.x)), r.z));
    float3 skyColour = SeaMirrorSky(mirrored, variance, viewPixel);
    float4 image = float4(0.0, 0.0, 0.0, 0.0);
    if (town)
    {
        // the town is mirrored by one ray a pixel through the copy of the picture: a ray turned by the whole ripples, a few pixels
        // long, lands on a thin bar of the town one pixel and beside it the next, and draws dark outlines; without them a lit window
        // is mirrored as one unbroken stripe. A part of their tilt breaks the stripe and keeps the bars whole
        const float2 tilt = waves + SEA_TOWN_RIPPLES * ripples;
        image = MarchReflection(p, reflect(-v, normalize(float3(-tilt.x, 1.0, -tilt.y))));
        skyColour *= 1.0 - image.a; // that part of the mirror holds the town instead of the sky (added after the fog)
    }
    float3 colour = lerp(SeaUp(SeaBody(seaShallow.rgb, seaDeep.rgb, v.y), bed, depth, v.y), skyColour, fresnel) +
                    WaterLights(p, n, v, l, variance, true, footprint);
    const float3 white = (skyUp * ambient + lightColor * 0.8) * 0.95; // a lying face's sky light
    const float foam = saturate(shore);
    colour = lerp(colour, white, foam) + inside;
    float3 haze;
    const float fog = StyleFog(SceneFog(p, haze), away, Style());
    const float3 shafts = LightShafts((p - eye) / max(away, 1.0e-4), away, pixel) * (1.0 - fog);
    // the reflected town is a piece of the same picture before the grade, so it is added as it is and graded once with the water
    return lerp(colour, seaDeep.rgb, fog) + shafts + image.rgb * (image.a * fresnel * (1.0 - foam) * (1.0 - fog));
}

// The pixel of the water. The sea's grid reads the depth of its water and its bed from the copy of the picture and the depth, draws
// the foam of its shore (both need the depth's change over a pixel) and is shaded by SeaShade, whole: what lies behind it is in its
// body. The canal, the pools and the falls keep a plain body blended over what is behind them; foam and the wet band their own.
float4 WaterPS(VSOut input, float3 n, float3 l, float3 v, float viewPixel)
{
    const float kind = input.knobs.x;
    const float opacity = saturate(input.knobs.w);
    const float3 p = input.worldPosition;
    const float2 pixel = input.position.xy;
    const float3 albedo = input.tone.rgb;
    const float diffuse = saturate(dot(n, l));
    const float3 skyLight = lerp(skyDown, skyUp, n.y * 0.5 + 0.5) * ambient;
    const StyleParams waterStyle = Style();
    if (kind > 3.5 && kind < 4.5)
    {
        // the sea: its place at rest (VSMain), the depth of the water from the copy of the depth under it (the distance along the view
        // turned into metres straight down; nothing behind it, the far plane: no bed), the foam of the shore, then SeaShade
        const float2 rest = input.colourUv;
        const float3 coast = SeaCoastAt(rest);
        const float behind = SceneDepthAt(pixel);
        const float depth = behind >= SSR_FAR * 0.999 ? SEA_NO_BED
                                                      : (behind - SsrLinearDepth(input.position.z)) * v.y / max(dot(-v, skyForward.xyz), 0.1);
        float shore = 0.0;
        if (dot(seaGlow.rgb, float3(1.0, 1.0, 1.0)) <= 0.0)
        {
            // the foam of the shore (ShoreFoam); on a calm sea a thinner band. By day the crests foam only near the coast, pale, in one
            // step (the glowing night has the glow instead)
            const float wobble = CloudNoise(p.x * 1.3 + time * 0.15, p.z * 1.3);
            shore = ShoreFoam(depth, wobble, time, fwidth(depth)) * (0.4 + 0.6 * saturate(seaParams.x));
            const float crest = SeaCrests(rest.x, rest.y, coast.x, time, seaParams.y, seaParams.z, seaParams.w, viewPixel * length(p - eye));
            const float near = crest * (1.0 - smoothstep(SEA_FOAM_NEAR, SEA_FOAM_FAR, coast.x));
            shore = max(shore, SEA_DAY_FOAM * AAStep(SEA_FOAM_CUT, near, max(fwidth(near), 1.0e-4)));
        }
        return float4(SeaShade(p, rest, v, l, viewPixel, pixel, coast, depth, sceneColour.Load(int3(pixel, 0)).rgb, shore, true), opacity);
    }
    float3 colour;
    float alpha;
    float3 seen = float3(0.0, 0.0, 0.0); // what of the picture the water reflects (MarchReflection), and how much of it
    float seenAmount = 0.0;
    if (kind > 5.5)
    {
        // foam: moving flecks, thinner at their edges
        const float2 cell = floor(p.xz * 6.0 + float2(time * 0.7, time * 0.4));
        const float fleck = Hash1(cell);
        const float drift = 0.5 + 0.5 * sin(time * 3.0 + fleck * 6.2831);
        colour = albedo * (skyLight + lightColor * (0.4 + 0.6 * diffuse)) + albedo * 0.15;
        alpha = opacity * lerp(0.35, 1.0, fleck * drift);
    }
    else if (kind > 4.5)
    {
        // the wet band: on the walls only (its top and bottom are inside the water and the air); darker toward its foot
        if (abs(n.y) > 0.5)
        {
            discard;
        }
        colour = albedo * skyLight;
        alpha = opacity * 0.5;
    }
    else
    {
        const bool flow = kind > 2.5;
        float3 nn = n;
        // the slopes inside a pixel that its normal does not draw, along the view and across it (WaterSpecular)
        const float2 variance = float2(0.5 * WATER_STILL_VARIANCE, 0.5 * WATER_STILL_VARIANCE);
        float streak = 0.0;
        if (n.y > 0.5)
        {
            float2 slope;
            float2 q = p.xz;
            if (flow)
            {
                // running along the longer side of the box, toward -x or -z
                const float2 along = length(world[0].xyz) >= length(world[2].xyz) ? float2(1.0, 0.0) : float2(0.0, 1.0);
                q += along * time * 2.5;
                const float lane = floor(dot(p.xz, float2(along.y, along.x)) * 5.0);
                // each streak ends in a cut one pixel wide (AAStep), its width the change of the place along it over a pixel
                const float run = frac(dot(q, along) * 0.6 + Hash1(float2(lane, 3.0)));
                const float cut = max(fwidth(dot(p.xz, along)) * 0.6, 1.0e-4);
                streak = smoothstep(0.75, 1.0, run) * (1.0 - AAStep(1.0 - 0.5 * cut, run, cut));
            }
            slope = Waves(q, 1.0, flow ? 0.35 : 0.18);
            nn = normalize(float3(-slope.x, 1.0, -slope.y));
        }
        else if (flow)
        {
            // falling: white streaks run down the face, each column at its own pace
            const float column = floor((p.x + p.z) * 6.0);
            const float pace = 0.8 + 0.6 * Hash1(float2(column, 7.0));
            const float run = frac(p.y * 0.9 + time * 2.6 * pace + Hash1(float2(column, 1.0)));
            const float cut = max(fwidth(p.y) * 0.9, 1.0e-4);
            streak = smoothstep(0.6, 1.0, run) * (1.0 - AAStep(1.0 - 0.5 * cut, run, cut));
            nn = normalize(n + 0.25 * float3(sin(p.y * 7.0 + time * 9.0), 0.0, cos(p.y * 5.0 + time * 7.0)));
        }
        // what the water mirrors, more of it the flatter one looks (Fresnel), the sky of the picture (StyleWaterSky) and the town
        // where the ray meets it on the screen (a lying surface only: a fall does not mirror)
        const float facing = saturate(dot(nn, v));
        const float fresnel = WaterFresnel(facing);
        const float3 r = reflect(-v, nn);
        const float4 town = n.y > 0.5 ? MarchReflection(p, r) : float4(0.0, 0.0, 0.0, 0.0);
        const float3 skyColour = RainOvercast(StyleWaterSky(fogColor, skyUp, r.y, waterStyle), styleMore.w) * (1.0 - town.a);
        const float3 body = albedo * (skyLight + lightColor * (0.25 + 0.5 * diffuse)) * lerp(1.0, 0.55, facing);
        colour = lerp(body, skyColour, fresnel) + WaterLights(p, nn, v, l, variance, n.y > 0.5, viewPixel * length(p - eye));
        const float3 white = (skyLight + lightColor * 0.8) * 0.95;
        const float foam = saturate(streak * 0.8);
        colour = lerp(colour, white, foam);
        seen = town.rgb;
        seenAmount = town.a * fresnel * (1.0 - foam);
        // what is behind shows through where one looks down (the bed), less where one looks across
        const float clear = flow ? 0.3 : 0.55;
        alpha = opacity * saturate(lerp(1.0 - clear, 1.0, fresnel) + streak * 0.5);
    }
    float3 haze;
    const float fogOfModel = SceneFog(p, haze);
    const float waterMetres = length(p - eye);
    haze = RainOvercast(StyleHaze(haze, waterMetres, waterStyle), styleMore.w);
    const float fog = StyleFog(fogOfModel, waterMetres, waterStyle);
    const float3 shafts = LightShafts((p - eye) / max(length(p - eye), 1.0e-4), length(p - eye), pixel) * (1.0 - fog);
    // the reflected town is a piece of the same picture before the grade, so it is added as it is and graded once with the water
    return float4(lerp(colour, haze, fog) + shafts + seen * (seenAmount * (1.0 - fog)), alpha);
}

#endif
