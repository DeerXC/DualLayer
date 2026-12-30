// atmosphere.hlsli - the air between the eye and a surface, and the sky behind it: the light shafts (a march
//                    through the shadow map: LightShafts), the colour of the sky on a ray (SkyGradient, AtmosphereColour, SkyContent,
//                    which the sky and the sea read), the fog (SceneFog, FogColour), the glow of a lit lamp in the air (HaloPS), the clear panes of a lantern (PanePS) and all of it
//                    over a shaded point (ThroughAir). The clouds and the stars themselves are in shaders/sky.hlsli. Part of
//                    shaders/models.hlsl, which includes it after cbuffer Object, struct VSOut and the depth of the picture (t4,
//                    SceneDepthAt): HaloPS reads them.
// Needs:             shaders/lighting.hlsli, rain.hlsli, frame.hlsli, sky.hlsli, reflect.hlsli and scenelight.hlsli (Style) first.
#ifndef DL_ATMOSPHERE_HLSLI
#define DL_ATMOSPHERE_HLSLI

// How near the sea the height `y` is: 1 up to [lighting] damp_from metres over it, 0 from damp_depth higher: the damp of the stone.
float NearSea(float y)
{
    return 1.0 - smoothstep(skyUpRay.w, skyUpRay.w + skyBand.z, y);
}

#define SHAFT_FEWEST 3   // samples along the shortest ray
#define SHAFT_REACH 48.0 // UNITS: metres: how far along the ray of sight the light shafts are looked for (the shadow map is 60 m round)

// A number 0 .. 1 that differs from pixel to pixel (interleaved gradient noise, Jimenez 2014): it moves the samples along a ray, so that the steps of
// the march do not show as bands.
float PixelNoise(float2 pixel)
{
    return frac(52.9829189 * frac(dot(pixel, float2(0.06711056, 0.00583715))));
}

// The light of the sun (or the moon) that the air scatters toward the eye along a ray of sight: the ray is walked in `steps` samples from
// the eye for `metres` (at most SHAFT_REACH), and each sample counts the light that the shadow map lets through at that point of the air.
// Only a ray that crosses the edge of a shadow shows a shaft (lighting.hlsli ShaftEdge): the rays through the gaps between the buildings;
// a ray that is all in the light is left to the fog. The air is thicker near the sea (as the fog, lighting.hlsli FogAir). Points outside the shadow map count as lit. 0 when the style has no shafts, when there is no shadow map or for
// the debug views that show the light in parts.
float3 LightShafts(float3 dir, float metres, float2 pixel)
{
    const float strength = styleLight.z;
    const bool partView = (gradeParams.z > 0.5 && gradeParams.z < 1.5) || gradeParams.z > 2.5; // the views 1, 3, 4, 5 show no shafts
    if (strength <= 0.0 || shadowParams.w <= 0.0 || partView)
    {
        return float3(0.0, 0.0, 0.0);
    }
    const float reach = min(metres, SHAFT_REACH);
    // the samples lie as far apart on a short ray as on a long one: a wall 10 m away has a fifth of the air before it, and a fifth of the shaft
    const int steps = clamp((int)ceil(styleLight.w * reach / SHAFT_REACH), SHAFT_FEWEST, 32);
    const float jitter = PixelNoise(pixel);
    float sum = 0.0;
    [loop]
    for (int i = 0; i < steps; ++i)
    {
        const float3 p = eye + dir * (reach * ((float)i + jitter) / (float)steps);
        const float4 lp = mul(float4(p, 1.0), lightViewProj);
        const float2 uv = lp.xy * float2(0.5, -0.5) + float2(0.5, 0.5);
        const float fade = ShadowEdgeFade(uv.x, uv.y);
        float passed = 1.0;
        if (fade > 0.0 && lp.z < 1.0 && lp.z > 0.0)
        {
            passed = shadowMap.SampleCmpLevelZero(shadowSampler, float3(uv, 0.0), lp.z - shadowParams.y);
        }
        const float air = lerp(0.35, 1.0, saturate(exp(-(p.y - waterGlow.w) / skyRight.w)));
        sum += lerp(1.0, passed, fade) * air;
    }
    const float amount = strength * ShaftPhase(dot(dir, toLight)) * ShaftEdge(sum / (float)steps) * (reach / SHAFT_REACH);
    return lightColor * amount;
}

// The bands of the sky by the sine of the height of a ray: the horizon colour (fogColor) at the horizon, the zenith colour from the height
// skyBand.x up (the sky_band of the set of light: low for a sky that is mostly its zenith, the dense navy of the night), and below the horizon
// the haze a little darker.
float3 SkyGradient(float altitude)
{
    const float up = smoothstep(0.0, skyBand.x, altitude);
    const float down = smoothstep(0.02, 0.75, -altitude);
    return lerp(lerp(fogColor, skyZenith.rgb, up), fogColor * 0.62, down);
}

// The sky without its clouds and stars on the ray: the bands, the rings round a low sun and the halo of the sun or the moon. `disc` 0 .. 1
// is how much of the bright core of the halo, which reads as the disc: none where the light's own image is drawn apart (the sea).
float3 AtmosphereColour(float3 ray, float disc)
{
    const float alignment = saturate(dot(ray, toLight));
    // Broad glow and a soft bright core; no noise or sky textures.
    // in the rain of the storm night (6.11) the moon is behind cloud: a soft glow and no disc (styleMore.w is 0 in the dry sets of light and in the plain view)
    const float halo = pow(alignment, 20.0) * 0.23 * RainMoonGlow(styleMore.w) + pow(alignment, SKY_SUN_CORE) * 0.37 * disc * RainMoonCore(styleMore.w);
    // the horizon of the sky has the hue that the far land fades to (StyleSky, 6.3): no band of the colour of the model over the pale hills
    const float3 gradient = RainOvercast(StyleSky(SkyGradient(ray.y), ray.y, Style()), styleMore.w);
    // round a low sun the rings of the evening (6.3); none round a high sun or the moon
    return SkySunRings(gradient, ray, toLight) + lightColor * (skyForward.w * halo * smoothstep(-0.02, 0.10, ray.y));
}

// The sky on the ray `ray` (linear colour, before the shafts and the grade) without its stars: the gradient and the halo, the clouds and
// the banks, or the clouds of the storm. `pixel` is the size of a pixel on the sphere of rays; `disc` as in AtmosphereColour. `open` (0 .. 1) is how
// much of the stars behind it shows (StarsOn). Drawn on the screen (PSSky) and into the map of the sky (PSSkyMap), which the sea mirrors.
float3 SkyContent(float3 ray, float pixel, float disc, out float open)
{
    const float3 bare = AtmosphereColour(ray, disc);
    open = 1.0;
    // the storm night (6.11): heaps of slate cloud over all of it, no star between them. They come and go with the overcast, as the moon's
    // glow goes and comes (RainMoonGlow)
    if (styleMore.w > 0.0)
    {
        const float2 at = SkyStormPlace(ray, time);
        const float2 moonward = normalize(SkyStormPlace(toLight, time) - at + float2(1.0e-5, 0.0)) * SKY_STORM_LIT;
        const SkyStormFields storm = SkyStormHeaps(at);
        const float3 lit = SkyStormLit(at, moonward, storm.heaps, storm.closed);
        open = RainMoonGlow(styleMore.w);
        return lerp(SkyStormClouds(bare, ray, toLight, storm.closed, lit, fwidth(storm.closed)), bare, open);
    }
    float3 sky = bare;
    // the clouds of the look (shaders/sky.hlsli), lit by the sun or the moon, their shade between the zenith and the haze
    const float3 shade = lerp(skyZenith.rgb, fogColor, 0.2) * skyZenith.w;
    // how much of the sun or the moon the lit side of a cloud and a bank takes (skyBand.y, the sky_cloud_light of the set): little at sunset
    // and at night, so that the clouds are darker than the sky (6.3)
    const float3 sunlit = lerp(shade, lightColor, skyBand.y);
    float hidden = 0.0;
    if (skyCover > 0.0)
    {
        // the noon and the evening: three rows of heaps, painted from the farthest to the nearest
        const float low = SkySunLow(toLight);
        const float2 at = SkyHeapPlace(ray, time);
        // the way to the sun on the map: across the view by the sine of the bearing to it, up by its height (so it turns evenly all round)
        const float3 across = normalize(float3(ray.z, 0.0, -ray.x) + float3(1.0e-5, 0.0, 0.0));
        const float2 toward = normalize(float2(dot(across, toLight), toLight.y));
        const float4 farRow = SkyHeap(at, SkyHeapFar(), toward, skyCover);
        const float4 middleRow = SkyHeap(at, SkyHeapMiddle(), toward, skyCover);
        const float4 nearRow = SkyHeap(at, SkyHeapNear(), toward, skyCover);
        const float3 dim = SkyHeapShade(skyZenith.rgb, fogColor, skyZenith.w, lightColor, skyBand.y, low);
        // the rim round a low sun in the set's own colour (sky_cloud_rim), already divided by the exposure, so it reaches the grade as written;
        // on the sun's half of the sky only: a white noon cloud has no warm rim
        const float rim = low * saturate(2.0 * dot(ray, toLight));
        sky = SkyHeapPaint(sky, farRow, fwidth(farRow), sunlit, dim, cloudRim.rgb, rim, bare, 0.45, skyClouds);
        sky = SkyHeapPaint(sky, middleRow, fwidth(middleRow), sunlit, dim, cloudRim.rgb, rim, bare, 0.2, skyClouds);
        sky = SkyHeapPaint(sky, nearRow, fwidth(nearRow), sunlit, dim, cloudRim.rgb, rim, bare, 0.0, skyClouds);
        hidden = max(farRow.x, max(middleRow.x, nearRow.x)) > 0.0 ? skyClouds : 0.0;
    }
    else if (skyClouds > 0.0)
    {
        // the clear night: two banks over the horizon, the far one pale in the haze and the near one taller over it, their rims the moon's
        const float3 farBank = SkyBank(ray, toLight, 8.0, 0.13, 0.0);
        const float3 bankShade = lerp(shade, bare, 0.4);
        const float3 bankLit = lerp(lerp(shade, sunlit, 0.35), bare, 0.4);
        const float3 bankRim = lightColor * 2.0;
        sky = SkyBankPaint(sky, ray, farBank, bankLit, bankShade, bankRim, bare, 0.45, skyClouds);
        const float3 nearBank = SkyBank(ray, toLight, 4.5, 0.24, 17.0);
        sky = SkyBankPaint(sky, ray, nearBank, bankLit, bankShade, bankRim, bare, 0.25, skyClouds);
        hidden = max(farBank.x, nearBank.x) * skyClouds;
    }
    open = 1.0 - hidden; // behind the clouds
    return sky;
}

// The stars and a falling star of the clear night on the ray, to be added to SkyContent, whose `open` says how much of them shows; none by
// day (`stars` is 0). A star is a pixel or two at any resolution (`pixel` the size of a pixel on the sphere of rays).
float3 StarsOn(float3 ray, float pixel, float open)
{
    if (stars * open <= 0.0)
    {
        return float3(0.0, 0.0, 0.0);
    }
    return (SkyStars(ray, pixel, time) + float3(0.82, 0.88, 1.0) * SkyFallingStar(ray, pixel, time)) * (open * stars);
}

// The sky the sea mirrors on the ray `ray` (unit, over the horizon), the mean over rays spread by `spread` radians round it: one read of
// the map of the sky at the level of that spread (sky.hlsli SkyMapLevel). WHY a map: the mean of a sky marched on the spot costs one march
// a ray, and few rays leave the clouds' hard cuts in it; the levels of a texture are means already made. The map holds no stars: even on
// the calm night the finest ripples (SEA_CAPILLARY) spread the light of a star over an area some hundreds of times its own, too thin to see,
// and drawn on the ray of each pixel a star was a scatter of white dots on the water.
float3 SkyMapAt(float3 ray, float spread)
{
    return skyMap.SampleLevel(skyMapSampler, SkyMapUv(ray), SkyMapLevel(spread)).rgb;
}

// How much of the light of the point `worldPos` the fog takes on its way to the eye (lighting.hlsli FogAmount), 0 .. the set's fog_most.
float SceneFog(float3 worldPos)
{
    const float metres = length(worldPos - eye);
    const float under = cloudRim.w > 0.0 ? FogUnderSky((worldPos.y - eye.y) / max(metres, 1.0e-4)) : 1.0;
    return under * FogAmount(eye.y - waterGlow.w, worldPos.y - waterGlow.w, metres, fogDensity, skyRight.w, skyBand.w, styleMore.x);
}

// UNITS: radians: how far round the bearing of sight the sky at the horizon is averaged for the colour of the fog: a bank of cloud is not
// drawn on a wall, the glow round a low sun still lies on its side
#define FOG_SPREAD 0.2

// The colour of the fog toward the point `worldPos`: the sky at the horizon in the bearing of sight, read from the map the sea mirrors at
// a coarse level. So what is far goes toward the very sky behind it, with its clouds, the rings round a low sun and the overcast. The set's
// fog_sky (cloudRim.w) reads it higher up: over the clear night's pale horizon the sky is a deep blue, and so is the air before a tower (6.3).
float3 FogColour(float3 worldPos)
{
    const float2 along = worldPos.xz - eye.xz;
    return skyMap.SampleLevel(skyMapSampler, SkyMapUv(float3(along.x, cloudRim.w * length(along), along.y)), SkyMapLevel(FOG_SPREAD)).rgb;
}

// The glow of a lit lamp in the air (DESIGN 6.3): drawn on the back faces of a sphere round the lamp (so each pixel once, the eye
// outside or inside it), with the copy of the picture's depth bound at t4 instead of as the depth buffer (render/ModelsScene.cpp DrawHalos).
// HaloScatter sums the light the air scatters along the ray up to the first surface, so a post, a wall or the traveller in front of
// the lamp is never covered; `core` (knobs.y) metres more let the lamp's own glass and frame not hide its heart. It fades to 0 at the
// sphere's rim, is added to the picture (that of the lighthouse also covers it, by its alpha), and lost in the fog like everything far away. knobs.w is its strength.
#define HALO_COVER 1.3 // how fast a covering glow hides what is behind it. TUNE: at 3 the sky was gone where the glow was still weak, and a brown ring stood round it
float4 HaloPS(VSOut input)
{
    const float3 centre = world[3].xyz;                // row vectors: the last row of the world matrix is the place
    const float radius = 0.5 * length(world[0].xyz);  // the sphere is 1 m across before its scale
    const float3 ray = normalize(input.worldPosition - eye);
    const float3 toLamp = centre - eye;
    const float along = dot(toLamp, ray);
    const float across2 = max(dot(toLamp, toLamp) - along * along, 0.0);
    // the depth buffer holds depth along the camera's forward axis: divided by the cosine of the ray to it, a distance along the ray
    const float depth = SceneDepthAt(input.position.xy);
    const float end = depth / max(dot(ray, skyForward.xyz), 1.0e-3) + input.knobs.y;
    const float edge = saturate(1.0 - across2 / (radius * radius));
    const float fog = SceneFog(centre);
    // wet air holds light: the glow is stronger in the rain (styleMore.z is the wet look, 0 in the dry sets of light and in the plain view)
    const float strength = input.knobs.w * RainHaloBoost(styleMore.z) * (1.0 - fog);
    const float glow = strength * HaloScatter(along, across2, end, input.knobs.y) * edge * edge;
    // 8 (scene/SceneData.h kMatHaloOver): it covers what stands behind the lamp, the sky, and not the lamp's own glass or a thing before it
    const float behind = smoothstep(0.0, radius, end - along);
    const float cover = input.knobs.x > 7.5 ? saturate(glow * HALO_COVER) * behind : 0.0;
    return float4(input.tone.rgb * glow, cover);
}

#define PANE_MIRROR 0.06 // UNITS: 0 .. 1: how much of the sky a clear pane mirrors straight on, in its band of shine and at the most toward its rim. TUNE
#define PANE_MIRROR_BAND 0.34
#define PANE_MIRROR_RIM 0.55
#define PANE_GREY 0.55   // how much of its colour that sky loses: blue on the blue sky behind it is not seen
#define PANE_BRIGHT 1.25
#define PANE_SLANT 0.45  // how far the bands lean
#define PANE_DOOR 0.342  // the sine of 20 degrees: half a door, on the east and on the west (KEEP IN SYNC: spec.LANTERN posts)

// The panes of the lighthouse's lantern (scene/SceneData.h kMatPane, DESIGN 7.13): the glass of an upright ring, drawn on the back faces of the cylinder it
// fills, with the depth of the picture at t4 as HaloPS has it. WHY worked out here: the ray of sight meets the ring twice, on its near and its far
// side, and the far glass has to be laid down first; two roots of one quadratic equation give both in their order, with nothing to sort.
// knobs.y: how high over the foot of the ring its two doors are open. knobs.w over 1: how full of the light of the lamp the panes are, brightest at the
// height of the lens and weaker toward the dome.
#define PANE_LAMP 0.93       // UNITS: metres over the foot of the ring: the middle of the lens
#define PANE_LAMP_FALL 2.0   // UNITS: metres: how far over it the light in the glass falls to a third. TUNE
#define PANE_LAMP_HOT 3.0    // how bright the glass full of light is there. TUNE
float4 PanePS(VSOut input)
{
    const float3 toEye = eye - world[3].xyz;
    const float radius = 0.49 * length(world[0].xyz); // inside the flat sides of the cylinder that is drawn
    const float halfHigh = 0.5 * length(world[1].xyz);
    const float3 ray = normalize(input.worldPosition - eye);
    const float pixel = length(fwidth(ray));
    const float end = SceneDepthAt(input.position.xy) / max(dot(ray, skyForward.xyz), 1.0e-3);
    const float a = max(dot(ray.xz, ray.xz), 1.0e-5);
    const float b = dot(toEye.xz, ray.xz);
    const float inside = b * b - a * (dot(toEye.xz, toEye.xz) - radius * radius);
    if (inside <= 0.0)
    {
        return 0.0;
    }
    float4 glass = 0.0; // its light and how much it covers
    for (int side = 0; side < 2; ++side)
    {
        const float t = (-b + (side == 0 ? 1.0 : -1.0) * sqrt(inside)) / a; // the far side first
        const float3 at = toEye + ray * t;
        const bool door = at.y + halfHigh < input.knobs.y && abs(at.z) < PANE_DOOR * radius;
        if (t <= 0.0 || t > end || abs(at.y) > halfHigh || door)
        {
            continue;
        }
        const float3 n = float3(at.x, 0.0, at.z) / radius;
        const float3 mirrored = reflect(ray, n);
        const float3 sky = AtmosphereColour(normalize(float3(mirrored.x, max(mirrored.y, 0.15), mirrored.z)), 0.0);
        const float3 shine = lerp(sky, dot(sky, float3(0.2126, 0.7152, 0.0722)), PANE_GREY) * PANE_BRIGHT;
        const float band = GlassBand(PANE_SLANT * at.y + atan2(at.z, at.x) * radius, 0.0, pixel * t);
        const float straight = lerp(PANE_MIRROR, PANE_MIRROR_BAND, band);
        const float share = lerp(straight, PANE_MIRROR_RIM, pow(1.0 - saturate(abs(dot(n, ray))), 5.0));
        const float over = (at.y + halfHigh - PANE_LAMP) / PANE_LAMP_FALL;
        const float full = saturate(input.knobs.w - 1.0) * exp(-over * over);
        glass = glass * (1.0 - share) + float4(shine * share, share);
        glass = glass * (1.0 - full) + float4(input.tone.rgb * (lerp(0.8, PANE_LAMP_HOT, exp(-2.0 * over * over)) * full), full);
    }
    return glass * (1.0 - SceneFog(world[3].xyz));
}

// The air between the eye and a lit point: fog (what is far melts into the background; a thing that
// glows, `glow` 0 .. 1, is seen through more of it, as a lamp in the mist), the light shafts of the air in front of the fog. The grade comes in the last pass (shaders/post.hlsl). `pixel`: SV_Position.xy (the
// noise of the shafts).
float3 ThroughAir(float3 shaded, float3 worldPos, float glow, float2 pixel, StyleParams style)
{
    const float3 offset = worldPos - eye;
    const float metres = length(offset);
    const float fog = SceneFog(worldPos) * (1.0 - 0.75 * saturate(glow));
    const float3 shafts = LightShafts(offset / max(metres, 1.0e-4), metres, pixel) * (1.0 - fog);
    return lerp(shaded, FogColour(worldPos), fog) + shafts;
}

#endif
