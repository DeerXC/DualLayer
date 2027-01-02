// wetground.hlsli - the town mirrored in level ground (docs/DESIGN.md 6.11, 12.1): in what is worn smooth or oiled, by day and night, and in the film
//                   of water of the storm night. One triangle over the screen after everything opaque, before the water (render/ModelsWater.cpp DrawWetGround).
// Why:            a surface (surface.hlsli) mirrors the sky and the lamps, which it can ask for by formula; the houses are only known once they
//                 are drawn. This pass reads the finished picture and its depth, as the water does, and lays what the ray from the ground meets
//                 (water.hlsli MarchHit) over them.
// Which pixels:   the place comes back from the depth, the normal from the places of the pixels next to it: level ground takes an image, by its
//                 gloss, which the opaque pass left in the alpha of the picture (lighting.hlsli GlossAlpha), and by the film where it is open to the
//                 rain (RainOpen). Rejected: a second target with the normals and the gloss, 32 MB at four samples for one pass.
// The look:       worn stone, no mirror: the image is drawn out up and down (WetSpread) and bent a little sideways (WET_WAVER). Dry, it comes only at a
//                 low angle (PolishMirror); wet, it is strong in puddles and weak on the stone between them (WetPuddle).
// Needs:          every part of shaders/models.hlsl before it (rain, reflect, water, surface).
#ifndef DL_WETGROUND_HLSLI
#define DL_WETGROUND_HLSLI

#define WET_FAR 90.0  // UNITS: metres: from here on the ground is a line on the screen and its image a grain
#define WET_DRY_WAVES 0.2 // the part of the film's waves that a smooth dry floor has
#define WET_TAPS 3    // the samples of the streak on each side of the place the ray meets

// The place in the world of what the picture shows at `pixel`, `metres` its distance along the view.
float3 WetPlace(float2 pixel, float2 size, out float metres)
{
    metres = SceneDepthAt(pixel);
    const float2 ndc = pixel / size * float2(2.0, -2.0) + float2(-1.0, 1.0);
    return eye + (skyForward.xyz + ndc.x * skyRight.xyz + ndc.y * skyUpRay.xyz) * metres;
}

// The step in the world from the pixel at p to the next one along `along`: of the two sides the one nearer in depth, which lies on the same face.
// w: how far the two sides are from one straight line, a part of the step (0 on a flat face).
float4 WetStep(float2 pixel, float2 along, float2 size, float3 p, float metres)
{
    float before;
    float after;
    const float3 a = WetPlace(pixel - along, size, before);
    const float3 b = WetPlace(pixel + along, size, after);
    const float3 nearer = abs(before - metres) < abs(after - metres) ? p - a : b - p;
    return float4(nearer, length(a + b - 2.0 * p) / length(nearer));
}

// The picture round `at`, drawn out up and down by `spread` (a part of the height of the screen, one sigma): their mean by a Gaussian.
float3 WetStreak(float2 at, float spread)
{
    float3 sum = float3(0.0, 0.0, 0.0);
    float whole = 0.0;
    for (int i = -WET_TAPS; i <= WET_TAPS; ++i)
    {
        const float sigmas = 2.0 * (float)i / (float)WET_TAPS;
        const float weight = exp(-0.5 * sigmas * sigmas);
        sum += sceneColour.SampleLevel(sceneSampler, saturate(at + float2(0.0, spread * sigmas)), 0.0).rgb * weight;
        whole += weight;
    }
    return sum / whole;
}

float4 PSWetGround(float4 position : SV_Position, float2 uv : TEXCOORD0) : SV_Target
{
    float2 size;
    sceneDepth.GetDimensions(size.x, size.y);
    float metres;
    const float3 p = WetPlace(position.xy, size, metres);
    if (metres > WET_FAR || p.y < waterGlow.w || SurgeHides(p, waterGlow.w, seaEnergy.z))
    {
        discard; // the sky, the bed of the sea, the flooded quay
    }
    const float4 across = WetStep(position.xy, float2(1.0, 0.0), size, p, metres);
    const float4 down = WetStep(position.xy, float2(0.0, 1.0), size, p, metres);
    const float3 n = normalize(cross(across.xyz, down.xyz)); // toward the eye
    const float level = WetLevel(n.y);
    const float gloss = GlossOfAlpha(sceneColour.Load(int3(position.xy, 0)).a) * level;
    const float wet = RainFilm(p.x, p.z, 1.0, RainWetness(1.0, styleMore.z)) * level;
    if (max(wet, gloss) <= 0.01 || min(across.w, down.w) > 0.5)
    {
        discard; // a wall, a roof, a slope; a leaf that happens to lie flat, whose neighbours do not
    }
    const float film = wet > 0.0 ? wet * RainOpen(p, float3(0.0, 1.0, 0.0)) : 0.0;
    if (max(film, gloss) <= 0.01)
    {
        discard; // dry stone under a roof
    }
    const float3 v = normalize(eye - p);
    const float puddle = WetPuddle(p.x, p.z);
    // how much ground a pixel covers, away from the eye (its longer side)
    const float footprint = metres * gradeMoment.z / max(v.y, 0.02);
    // the tilt of the film: sideways in slow waves, along the view in short strokes, each gone where a pixel is too coarse for it. Stone has a little of it: with all of
    // it the near slabs were spotted with pieces of the houses
    const float waves = lerp(WET_DRY_WAVES, 1.0, saturate(film * 4.0));
    const float2 away = normalize(v.xz + float2(1.0e-5, 0.0));
    const float sideways = (WetNoise(p.x / WET_WAVER_SIZE, p.z / WET_WAVER_SIZE) - 0.5) * waves * WET_WAVER * WetDetail(footprint, WET_WAVER_SIZE);
    const float along = (WetNoise(p.x / WET_BREAK_SIZE + 17.3, p.z / WET_BREAK_SIZE - 9.1) - 0.5) * waves * WET_BREAK * WetDetail(footprint, WET_BREAK_SIZE);
    const float tanUp = length(skyUpRay.xyz);
    float3 image = float3(0.0, 0.0, 0.0);
    float met = 0.0;
    for (int ray = 0; ray < 3; ++ray)
    {
        const float2 tilt = float2(-away.y, away.x) * sideways + away * (along + WET_ROUGH * (float)(ray - 1));
        const float4 hit = MarchHit(p, reflect(-v, normalize(float3(tilt.x, 1.0, tilt.y))), WET_STEPS, WET_GROW);
        const float kept = hit.z * smoothstep(0.0, WET_TOP, hit.y);
        if (kept > 0.0)
        {
            image += WetStreak(hit.xy, WetSpread(metres, hit.w, tanUp)) * kept;
            met += kept;
        }
    }
    if (met <= 0.0)
    {
        discard; // nothing on the screen: the film keeps the sky it mirrors
    }
    const float strength = max(film * lerp(WET_STONE_IMAGE, WET_PUDDLE_IMAGE, puddle) * RainFilmMirror(v.y), gloss * PolishMirror(v.y)) * met / 3.0;
    return float4(image / met, saturate(strength) * (1.0 - smoothstep(0.7 * WET_FAR, WET_FAR, metres)));
}

#endif
