// water.hlsli - the water (knobs.x from 2 on, src/scene/SceneData.h kMatWater ..; docs/DESIGN.md 6.6): the waves of still water and
//               the ripples of the sea (sums of travelling sines that turn the normal; the sea's swell is in seawaves.hlsli), the walk of
//               the reflected ray through the copy of the picture (MarchReflection, the arithmetic in shaders/reflect.hlsli), the columns
//               of the sun and the lamps (WaterGlow), and the pixel of the water itself (WaterPS, called by PSMain). Part of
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

// One ripple of the sea at p (metres), added into slope: `wavelength` metres long, running along `dir` at the pace of a wave of deep
// water of that length (omega = sqrt(g k)), tilting the surface by at most `tilt`. It fades out where it is shorter than eight pixels of
// the view (`footprint`: metres a pixel there; seawaves.hlsli SeaSeen): a ripple of two or three pixels would only flicker.
void SeaRipple(float2 p, float2 dir, float wavelength, float tilt, float footprint, inout float2 slope)
{
    const float k = 6.2831853 / wavelength;
    const float phase = dot(dir, p) * k - time * sqrt(SEA_GRAVITY * k);
    slope += dir * (SeaSeen(wavelength, footprint) * tilt * cos(phase));
}

// The slope of the ripples on the sea at p (metres), `strength` 0 .. 2 (seaParams.x): four short waves across the swell, which only turn
// the normal (the swell and the waves of the coast are in seawaves.hlsli). A calm sea keeps a little of them: the dashes of the light.
float2 SeaRipples(float2 p, float strength, float footprint)
{
    float2 slope = float2(0.0, 0.0);
    const float chop = 0.35 + 0.65 * strength;
    SeaRipple(p, float2(-0.37, 0.93), 4.3, 0.035 * chop, footprint, slope);
    SeaRipple(p, float2(0.66, -0.75), 2.7, 0.03 * chop, footprint, slope);
    SeaRipple(p, float2(-0.98, -0.2), 1.6, 0.025 * chop, footprint, slope);
    SeaRipple(p, float2(0.2, 0.98), 1.05, 0.02 * chop, footprint, slope);
    return slope;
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

#define GLINT_BRIGHT 3.0  // the column of the sun at glint 1: three times the sun's own light, so the bloom catches it (the flare)
#define STREAK_BRIGHT 4.0 // a lamp's column at water_lamps 1: about as bright as the lamp's glass seen in the water
#define STREAK_BAND 0.3   // UNITS: metres: the least depth of a band of ripples that breaks a column (StreakBreak)
#define SEA_DAY_FOAM 0.6  // the foam of the crests by day: a pale part of white (the clear night has the glow instead)
#define SEA_FOAM_NEAR 3.0 // UNITS: metres from the coast: the crests by day are foam up to here ...
#define SEA_FOAM_FAR 8.0  // ... and none from here out: the open sea by day has no white crests (6.6)
#define SEA_FOAM_CUT 0.7  // the crests' foam by day is drawn where SeaCrests is over this

// How much of a column of light is left at `fromEye` (p - eye, metres) (6.10 step 4): the image of a light in water is broken by
// ripples into bands across the view, a bright dash, then a dark gap; far away a band is six pixels deep (`footprint` metres a
// pixel), so the column is a stack of short dashes, as in the key frame. An eye high over the water (DashCut) sees the ripples
// from above: each band is cut across into dashes DashWidth wide (reflect.hlsli), about half of them dark, so the column is a
// path of short dashes and no comb of long rings; each band shifts its cuts by its own amount, so two bands' cuts do not line up.
// `drift` moves the bands toward the eye.
float StreakBreak(float3 fromEye, float footprint, float drift)
{
    const float metres = length(fromEye);
    const float band = max(STREAK_BAND, footprint * 6.0);
    const float t = metres / band + drift;
    const float k = floor(t);
    const float lit = step(0.4, Hash1(float2(k, 7.0)));            // about three bands in five are lit
    const float inside = smoothstep(0.0, 0.25, frac(t)) * smoothstep(1.0, 0.75, frac(t)); // a soft edge to each band
    const float cut = DashCut(-fromEye.y);
    if (cut <= 0.0)
    {
        return lit * inside;
    }
    const float down = -fromEye.y / max(metres, 1.0e-4);
    const float s = atan2(fromEye.z, fromEye.x) * length(fromEye.xz) / DashWidth(band, down) + Hash1(float2(k, 3.0));
    const float dark = step(Hash1(float2(k, floor(s))), DASH_DARK * cut);                    // a cut piece left dark
    const float edge = lerp(1.0, smoothstep(0.0, 0.1, frac(s)) * smoothstep(1.0, 0.9, frac(s)), cut); // a soft edge to each cut
    return lit * inside * edge * (1.0 - dark);
}

// The light on the water at p (reflect.hlsli, DESIGN 6.6 and 6.10): the column under the sun or the moon and, on lying water, the
// columns of the lit lamps, each cut into short dashes (LightSteps). `nBase` is the normal without the ripples (the swell and the waves
// of the coast, or the plain surface), `l` toward the sun or the moon, `footprint` metres a pixel here, `fresnel` how much the water
// mirrors at this angle. The column is where the mirror of `nBase` points near the light (LightColumn: narrow across, long toward the
// eye), so the swell sways it; the dashes are the bands of StreakBreak, drifting toward the eye.
float3 WaterGlow(float3 p, float3 nBase, float3 v, float3 l, float footprint, bool sea, float fresnel, bool lying)
{
    const float chop = sea ? 0.35 + 0.65 * seaParams.x : 0.35; // the ripples of a calm sea or a puddle stay
    const float3 rBase = reflect(-v, nBase);
    const float3 toLight = WaterLightDirection(l, waterGlow.z);
    const float dash = StreakBreak(p - eye, footprint, time * 0.6);
    const float column = LightColumn(rBase, toLight, COLUMN_ACROSS, COLUMN_ALONG * (0.4 + chop));
    // under cloud there is no column of the moon: the sky of the rain has no moon disc (RainGlint)
    float3 glow = lightColor * (LightSteps(column, dash) * GLINT_BRIGHT * waterGlow.x * RainGlint(styleMore.w));
    if (lying && waterGlow.y > 0.0)
    {
        // each lit lamp near enough, its image drawn out toward the eye; longer on a rougher sea. A lamp far beyond its own light is
        // left out.
        const float along = STREAK_ALONG * (0.4 + chop);
        float3 streaks = float3(0.0, 0.0, 0.0);
        const int count = LitLampCount();
        [loop]
        for (int i = 0; i < count; ++i)
        {
            const float3 toLamp = lampPos[i].xyz - p;
            const float metres = length(toLamp);
            const float reach = saturate(1.0 - metres / (lampPos[i].w * 4.0));
            if (reach > 0.0)
            {
                streaks += lampTint[i].xyz * (LightSteps(LightColumn(rBase, toLamp / metres, STREAK_ACROSS, along) * reach, dash));
            }
        }
        glow += streaks * (STREAK_BRIGHT * waterGlow.y * lerp(0.25, 1.0, fresnel));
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
    float3 colour;
    float alpha;
    float hidden = 0.0; // the part of the alpha the depth adds over the bed it hides (SeaSeenThrough): the deep water's own light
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
        const bool sea = kind > 3.5;
        const bool flow = kind > 2.5 && !sea;
        float3 nn = n;
        float3 nBase = n; // the normal without the ripples: where the column of a light lies (WaterGlow)
        float streak = 0.0;
        float shore = 0.0;
        float through = 1.0; // how much of what lies behind shows through (SeaSeenThrough): the sea's own depth, all for other water
        float3 inside = float3(0.0, 0.0, 0.0); // the glow of the sea from inside (SeaGlowAt): the glowing night only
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
            if (sea)
            {
                // the waves at the place at rest (VSMain): the swell, the waves of the coast down the gradient of the distance from it,
                // and the ripples over both
                const float2 rest = input.colourUv;
                const float footprint = viewPixel * length(p - eye);
                float metres = SEA_COAST_REACH * 2.0; // without a map of the shore the whole sea is open sea
                float2 downhill = float2(0.0, 0.0);
                if (seaGlow.w > 0.0)
                {
                    const float2 uv = (rest - shoreMap.xy) * shoreMap.zw;
                    metres = shoreDistance.SampleLevel(sceneSampler, uv, 0.0) * seaGlow.w;
                    // the gradient of the distance over a metre each way: the way out to sea, at a right angle to the coast's fronts
                    downhill = float2(shoreDistance.SampleLevel(sceneSampler, uv + float2(shoreMap.z, 0.0), 0.0),
                                      shoreDistance.SampleLevel(sceneSampler, uv + float2(0.0, shoreMap.w), 0.0)) * seaGlow.w - metres;
                }
                const float3 swell = SeaSwellNormal(rest.x, rest.y, time, seaParams.y, seaParams.z, seaParams.w, footprint);
                const float2 base = -swell.xz / swell.y + downhill * SeaCoastSlope(metres, time, seaParams.y);
                nBase = normalize(float3(-base.x, 1.0, -base.y));
                slope = base + SeaRipples(q, seaParams.x, footprint);
                // the depth of the water here from the copy of the depth under it, the distance along the view turned into metres
                // straight down
                const float behind = SceneDepthAt(pixel);
                const float down = (behind - SsrLinearDepth(input.position.z)) * v.y / max(dot(-v, skyForward.xyz), 0.1);
                through = SeaSeenThrough(down);
                if (dot(seaGlow.rgb, float3(1.0, 1.0, 1.0)) > 0.0)
                {
                    // the glowing night: the water glows where it is stirred (SeaGlowAt), and has no white foam
                    inside = SeaGlowAt(rest, v, footprint, metres, down, length(p - eye));
                }
                else
                {
                    // the foam of the shore (ShoreFoam); on a calm sea a thinner band. By day the crests foam only near the coast, pale,
                    // in one step
                    const float wobble = CloudNoise(p.x * 1.3 + time * 0.15, p.z * 1.3);
                    shore = ShoreFoam(down, wobble, time, fwidth(down)) * (0.4 + 0.6 * saturate(seaParams.x));
                    const float crest = SeaCrests(rest.x, rest.y, metres, time, seaParams.y, seaParams.z, seaParams.w, footprint);
                    const float near = crest * (1.0 - smoothstep(SEA_FOAM_NEAR, SEA_FOAM_FAR, metres));
                    shore = max(shore, SEA_DAY_FOAM * AAStep(SEA_FOAM_CUT, near, max(fwidth(near), 1.0e-4)));
                }
            }
            else
            {
                slope = Waves(q, 1.0, flow ? 0.35 : 0.18);
            }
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
        // the sky in the water (Fresnel: more of it the flatter one looks), the sun as a glint, the body of the water below
        const float facing = saturate(dot(nn, v));
        const float fresnel = 0.02 + 0.98 * pow(saturate(1.0 - facing), 5.0);
        const float3 r = reflect(-v, nn);
        // the sky in the water is the sky of the picture (StyleWaterSky): the sea meets the horizon in its colour
        // the sea is a mirror of the whole sky (SkyContent: the clouds, the banks, the stars); the ray is kept just over the horizon, as a
        // wave can turn it under it
        const float3 mirrored = normalize(float3(r.x, max(r.y, 0.004), r.z));
        float3 skyColour = sea ? SkyContent(mirrored, viewPixel, SKY_CLOUD_STEPS_SEA)
                               : RainOvercast(StyleWaterSky(fogColor, skyUp, r.y, waterStyle), styleMore.w);
        // the town in the water, where the ray meets it on the screen (a lying surface only: a fall does not mirror)
        const float4 town = n.y > 0.5 ? MarchReflection(p, r) : float4(0.0, 0.0, 0.0, 0.0);
        skyColour *= 1.0 - town.a; // that part of the mirror holds the town instead of the sky (added below, after the fog)
        const float3 body = albedo * (skyLight + lightColor * (0.25 + 0.5 * diffuse)) * lerp(1.0, 0.55, facing);
        colour = lerp(body, skyColour, fresnel);
        if (sea)
        {
            colour = lerp(colour, seaDeep.rgb, seaDeep.w); // the open sea's own colour of the set (the dark ultramarine of a night)
        }
        colour += WaterGlow(p, nBase, v, l, viewPixel * length(p - eye), sea, fresnel, n.y > 0.5);
        const float3 white = (skyLight + lightColor * 0.8) * 0.95;
        const float foam = saturate(streak * 0.8 + shore);
        colour = lerp(colour, white, foam) + inside;
        seen = town.rgb;
        seenAmount = town.a * fresnel * (1.0 - foam);
        // seen into where one looks down (the bed shows through), less where one looks across; the sea and falls are dense. The deep
        // sea hides its bed: the part of what is behind that the depth takes away is `hidden`
        const float clear = sea ? 0.2 : (flow ? 0.3 : 0.55);
        alpha = opacity * saturate(lerp(1.0 - clear, 1.0, fresnel) + streak * 0.5 + shore);
        hidden = opacity * saturate(lerp(1.0 - clear * through, 1.0, fresnel) + streak * 0.5 + shore) - alpha;
    }
    float3 haze;
    const float fogOfModel = SceneFog(p, haze);
    const float waterMetres = length(p - eye);
    haze = RainOvercast(StyleHaze(haze, waterMetres, waterStyle), styleMore.w);
    if (kind > 3.5 && kind < 4.5)
    {
        haze = lerp(haze, seaDeep.rgb, seaDeep.w); // the open sea keeps the set's own colour to the horizon (the dark ultramarine of a night)
    }
    const float fog = StyleFog(fogOfModel, waterMetres, waterStyle);
    const float3 shafts = LightShafts((p - eye) / max(length(p - eye), 1.0e-4), length(p - eye), pixel) * (1.0 - fog);
    // the reflected town is a piece of the same picture before the grade, so it is added as it is and graded once with the water
    const float3 lit = lerp(colour, haze, fog) + shafts + seen * (seenAmount * (1.0 - fog));
    // where the deep sea hides its bed, the light it sends back instead is the sky under the horizon along the view: what showed
    // through the open sea where nothing was behind it, so the sea over the ground, over the bed and over nothing is one colour
    const float shown = alpha + hidden;
    return float4((lit * alpha + AtmosphereColour(-v) * hidden) / max(shown, 1.0e-4), shown);
}

#endif
