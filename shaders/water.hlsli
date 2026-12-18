// water.hlsli - the water (knobs.x from 2 on, src/scene/SceneData.h kMatWater ..; docs/DESIGN.md 6.6): the waves of still water
//               and of the sea (sums of travelling sines that turn the normal), the walk of the reflected ray through the copy of
//               the picture (MarchReflection, the arithmetic in shaders/reflect.hlsli), the glints of the sun and the streaks of the
//               lamps (WaterGlow, LampStreaksAt), and the pixel of the water itself
//               (WaterPS, called by PSMain). Part of shaders/models.hlsl, which includes it after the copy of the picture (t3, t4,
//               s1: sceneColour, SceneDepthAt), cbuffer Object and struct VSOut.
// Needs:        shaders/lighting.hlsli, rain.hlsli, frame.hlsli, sky.hlsli, reflect.hlsli, scenelight.hlsli, atmosphere.hlsli and
//               seaglow.hlsli first.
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

// One wave of the sea at p (metres), added into slope: `wavelength` metres long, running along `dir` at the pace of a wave of deep water
// of that length (omega = sqrt(g k)), tilting the surface by at most `tilt`. It fades out where it is shorter than eight pixels of the
// view (`footprint`: metres a pixel there), as a texture fades into its smaller mips: a wave of two or three pixels would only flicker.
void SeaWave(float2 p, float2 dir, float wavelength, float tilt, float footprint, inout float2 slope)
{
    const float k = 6.2831853 / wavelength;
    const float phase = dot(dir, p) * k - time * sqrt(9.81 * k);
    const float seen = saturate((wavelength / max(footprint, 1.0e-4) - 4.0) / 4.0);
    slope += dir * (seen * tilt * cos(phase));
}

// The slope of the surface of the sea at p (metres), `strength` 0 .. 2 (seaParams.x): a long swell from the open sea, two waves of 31
// and 19 m, and a chop of four short waves across it, which breaks the mirror into streaks along the view. The swell has no white
// crests: long white lines on the sea are not drawn (docs/DESIGN.md 6.6).
float2 SeaWaves(float2 p, float strength, float footprint)
{
    float2 slope = float2(0.0, 0.0);
    SeaWave(p, float2(0.96, 0.28), 31.0, 0.05 * strength, footprint, slope);
    SeaWave(p, float2(0.83, 0.56), 19.0, 0.035 * strength, footprint, slope);
    const float chop = 0.35 + 0.65 * strength; // a calm sea keeps a little chop: the streaks of the lamps
    SeaWave(p, float2(-0.37, 0.93), 4.3, 0.035 * chop, footprint, slope);
    SeaWave(p, float2(0.66, -0.75), 2.7, 0.03 * chop, footprint, slope);
    SeaWave(p, float2(-0.98, -0.2), 1.6, 0.025 * chop, footprint, slope);
    SeaWave(p, float2(0.2, 0.98), 1.05, 0.02 * chop, footprint, slope);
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

#define GLINT_BRIGHT 3.0  // a spark of the sun at glint 1: three times the sun's own light, so the bloom catches it (the flare)
#define STREAK_BRIGHT 4.0 // a lamp's streak at water_lamps 1: about as bright as the lamp's glass seen in the water
#define GLINT_CELL 0.15   // UNITS: metres: the smallest cell of the surface that flashes on its own
#define STREAK_BAND 0.3   // UNITS: metres: the least depth of a band of ripples that breaks a streak (StreakBreak)

// How much of a lamp's streak is left at `metres` from the eye (6.10 step 4): the image of a lamp in water or wet stone is broken by
// ripples into bands across the view, a little bright patch, then a dark gap; far away a band is a few pixels deep (`footprint`
// metres a pixel), so the streak is a column of dots, as in the key frame. `drift` moves the bands toward the eye (water), 0 for stone.
float StreakBreak(float metres, float footprint, float drift)
{
    const float band = max(STREAK_BAND, footprint * 3.0);
    const float t = metres / band + drift;
    const float k = floor(t);
    const float lit = step(0.4, Hash1(float2(k, 7.0)));            // about three bands in five are lit
    const float inside = smoothstep(0.0, 0.25, frac(t)) * smoothstep(1.0, 0.75, frac(t)); // a soft edge to each band
    return lit * inside;
}

// The images of the lit lamps along the reflected ray `r` from p (reflect.hlsli LampStreak), each `across` radians wide and `along`
// long, broken by StreakBreak: what the water adds of the lamps. A lamp far beyond its own light is left out.
float3 LampStreaksAt(float3 p, float3 r, float across, float along, float footprint, float drift)
{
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
            streaks += lampTint[i].xyz * (LampStreak(r, toLamp / metres, across, along) * reach);
        }
    }
    return streaks * StreakBreak(length(p - eye), footprint, drift);
}

// The glow of the light on water at p (reflect.hlsli, DESIGN 6.6 and 6.10): the glitter of the sun or the moon, sparks over a soft
// sheen along its path, and on lying water the streaks of the lit lamps. `nn` is the normal with its waves, `r` the reflected ray,
// `l` toward the sun or the moon, `footprint` metres a pixel here, `fresnel` how much the water mirrors at this angle.
float3 WaterGlow(float3 p, float3 nn, float3 v, float3 r, float3 l, float footprint, bool sea, float fresnel, bool lying)
{
    const float chop = sea ? 0.35 + 0.65 * seaParams.x : 0.35; // the ripples of a calm sea or a puddle stay
    // the glitter: a cell flashes as GlintSpark says, cells doubling in size where a pixel covers more than one (as a texture's
    // smaller mips), so far away a spark is still about a pixel and not a flicker of many cells in one pixel
    const float3 toLight = WaterLightDirection(l, waterGlow.z);
    const float path = GlintPath(nn, toLight, v, waterGlow.w * chop);
    float3 glow = float3(0.0, 0.0, 0.0);
    if (path > 1.0e-3)
    {
        const float cellSize = GLINT_CELL * exp2(ceil(log2(max(footprint * 1.5 / GLINT_CELL, 1.0))));
        const float2 cell = floor(p.xz / cellSize + float2(time * 0.25, time * 0.1)); // drifting with the chop
        const float twinkle = 0.55 + 0.45 * sin(time * 1.3 + Hash1(cell + float2(17.0, 5.0)) * 6.2831853);
        const float spark = GlintSpark(path, Hash1(cell), twinkle);
        // under cloud there is no glint of the moon on the water: the sky of B in the rain has no moon disc (RainGlint)
        glow += lightColor * ((GLINT_SHEEN * path + (1.0 - GLINT_SHEEN) * spark) * GLINT_BRIGHT * waterGlow.x * RainGlint(styleMore.w));
    }
    // the streaks of the lamps: each lit lamp near enough, its image drawn out along the waves; longer on a rougher sea
    if (lying && waterGlow.y > 0.0)
    {
        const float along = STREAK_ALONG * (0.4 + chop);
        const float3 streaks = LampStreaksAt(p, r, STREAK_ACROSS, along, footprint, time * 0.6);
        glow += streaks * (STREAK_BRIGHT * waterGlow.y * lerp(0.25, 1.0, fresnel));
    }
    return glow;
}

// The glow of the sea from inside at p (seaglow.hlsli, DESIGN 6.6), seen along v, `footprint` metres a pixel: the shore from the map of
// the distance from the coast (none without a map), the crests from the fold of the waves (fewer on the open sea), the faint layer and its sparkles, times the
// set's colour. Each step's edge is as wide as its mask changes over a pixel.
float3 SeaGlowAt(float3 p, float3 v, float footprint)
{
    float shore = 0.0;
    float metres = SEA_NEAR; // without a map the whole sea is open sea
    if (seaGlow.w > 0.0)
    {
        metres = shoreDistance.SampleLevel(sceneSampler, (p.xz - shoreMap.xy) * shoreMap.zw, 0.0) * seaGlow.w;
        const float wobble = CloudNoise(p.x * 0.35 + time * 0.05, p.z * 0.35);
        shore = SeaShoreGlow(metres, wobble, time, max(fwidth(metres), 1.0e-4));
    }
    const float crest = SeaCrestShape(SeaCrest(SeaFold(p.x, p.z, time, footprint)), p.x, p.z, time) * SeaNearShore(metres);
    const float steps = SeaSteps(crest, max(fwidth(crest), 1.0e-4));
    const float inner = SeaInnerGlow(p.x, p.z, v, time);
    const float spark = SeaSparkles(p.x, p.z, time, footprint);
    return seaGlow.rgb * SeaGlowMask(shore, steps, inner, spark);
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
        float streak = 0.0;
        float shore = 0.0;
        float3 inside = float3(0.0, 0.0, 0.0); // the glow of the sea from inside (SeaGlowAt): the clear night only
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
                slope = SeaWaves(q, seaParams.x, viewPixel * length(p - eye));
            }
            else
            {
                slope = Waves(q, 1.0, flow ? 0.35 : 0.18);
            }
            nn = normalize(float3(-slope.x, 1.0, -slope.y));
            // the foam of the shore (ShoreFoam): the depth of the water here from the copy of the depth under it, the distance along the
            // view turned into metres straight down; on a calm sea a thinner band
            if (sea)
            {
                const float behind = SceneDepthAt(pixel);
                const float down = (behind - SsrLinearDepth(input.position.z)) * v.y / max(dot(-v, skyForward.xyz), 0.1);
                const float wobble = CloudNoise(p.x * 1.3 + time * 0.15, p.z * 1.3);
                shore = ShoreFoam(down, wobble, time, fwidth(down)) * (0.4 + 0.6 * saturate(seaParams.x));
                if (dot(seaGlow.rgb, float3(1.0, 1.0, 1.0)) > 0.0)
                {
                    // the foam of the shore is the glow then; the white foam from the depth would ring every post of the quay
                    inside = SeaGlowAt(p, v, viewPixel * length(p - eye));
                    shore = 0.0;
                }
            }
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
        colour = lerp(body, skyColour, fresnel) + WaterGlow(p, nn, v, r, l, viewPixel * length(p - eye), sea, fresnel, n.y > 0.5);
        const float3 white = (skyLight + lightColor * 0.8) * 0.95;
        const float foam = saturate(streak * 0.8 + shore);
        colour = lerp(colour, white, foam) + inside;
        seen = town.rgb;
        seenAmount = town.a * fresnel * (1.0 - foam);
        // seen into where one looks down (the bed shows through), less where one looks across; the sea and falls are dense
        const float clear = sea ? 0.2 : (flow ? 0.3 : 0.55);
        alpha = opacity * saturate(lerp(1.0 - clear, 1.0, fresnel) + streak * 0.5 + shore);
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
