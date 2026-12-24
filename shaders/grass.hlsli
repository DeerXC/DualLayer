// grass.hlsli - the grass of the island (docs/DESIGN.md 6.13): tufts of opaque blades, each blade made here from the row of its tuft (render/Grass.h) and SV_VertexID.
// Stream:    one row a tuft, no corners; render/ModelsGrass.cpp draws them square by square.
// Colour:    the ground's own under the root (ground.hlsli GroundKindColour), so grass and ground are one mass and the grass is straw where the ground is; the blade is lighter
//            toward its tip, by its clump, and the lift fades with the distance: far off grass is the ground.
// Light:     the light of the ground at the root (surface.hlsli), with the ground's normal turned a little out of the clump, so a clump has a side to the sun and a side in the
//            shade in the ground's own steps. It is one for a blade, so the vertex shader works it out: a pixel under a thin blade is lit for its colour alone, and a
//            shadow ends along whole blades. Rejected: the normal of each blade, whose hard steps would be noise.
// Edges:     opaque, by the samples of the picture; no blade is under a pixel wide (GrassWidth). It casts no shadow: the map's texel is wider than a blade.
// Kind:      the edge between two kinds is drawn by the ground's shader where a noise puts it, so the same function is asked here: a blade whose root is not on grass is folded.
// Needs:     every part of shaders/models.hlsl before it, wind.hlsli and grassblade.hlsli.
#ifndef DL_GRASS_HLSLI
#define DL_GRASS_HLSLI

#define GRASS_EARS 0x1000000u // KEEP IN SYNC: render/Grass.h kGrassEars, kGrassBed, kGrassWild, kGrassRadius
#define GRASS_BED 0x2000000u
#define GRASS_WILD 0x4000000u
#define GRASS_GROWN 1.7       // on a bed the grass is this much higher after the storm (StormLook)
#define GRASS_OVER 0.18       // UNITS: metres: a blade may stand this far out on earth or sand, so the line of the edge is broken
#define GRASS_SUNLIT 3.0      // the lift of a tip is for light up to this many times the colour (the full sun): under a lamp or in the sheen of the rain it would be white
#define GRASS_RADIUS 0.25
#define GRASS_LIGHT 0.34      // the tip is this much lighter than the root
#define GRASS_TONE 0.10       // ... and this much more or less by its clump
#define GRASS_DARK 0.06       // the root is this much darker than the ground: the tuft stands on it
#define GRASS_SUN float3(1.06, 1.0, 0.80) // the hue of the tip: toward yellow
#define GRASS_EAR float3(1.32, 1.18, 1.00) // the ears: dry straw over the green
#define GRASS_THROUGH 0.30    // the part of the sun that comes through a tip seen against it
#define GRASS_SHADE 1.1       // a tip out of the sun is lifted this much more, as far as grass is drawn: dark blades before a pale wall are a black comb
#define GRASS_MOONLIT 0.35    // the part of the lift under the moon, whose light is blue: it has no yellow to give, and a clump under a lamp of the night stays one mass
#define GRASS_CLUMP 0.28      // the normal is turned this far out of the clump
#define GRASS_WET 0.6         // the part of the rain's sheen it takes: blades hold no sheet of water, but with less of it they stood as dark chips on a lit wet slope
#define GRASS_CALM_FROM 6.5   // UNITS: pixels: the lift of the tip and the turn of the normal fade where a blade is thinner than this: of another tone than the ground it would flicker
#define GRASS_CALM_TO 2.8     // ... to here, where grass is the colour of the ground

struct VSGrassIn
{
    float4 foot : FOOT;     // xyz: the middle of the tuft, w: the height of its blades (metres)
    float4 normal : NORMAL; // xyz: the ground's, w: how light the clump is
    float4 shape : SHAPE;   // the way the clump leans (a turn), how far (radians), the radius over GRASS_RADIUS, the order
    uint seed : SEED;
};

struct VSGrassOut
{
    float4 position : SV_Position;
    float3 worldPosition : TEXCOORD0;
    float3 light : TEXCOORD1; // the light it sends to the eye, before the air
};

// Four numbers 0 .. 1 of the blade `key` (Jarzynski and Olano 2020, "Hash Functions for GPU Rendering", pcg).
float4 GrassDraw(uint key)
{
    uint4 v = key * uint4(1664525u, 22695477u, 1103515245u, 134775813u) + uint4(1013904223u, 1u, 12345u, 2531011u);
    v = ((v >> ((v >> 28u) + 4u)) ^ v) * 277803737u;
    v = (v >> 22u) ^ v;
    return float4(v & 0xffffu) / 65535.0;
}

VSGrassOut VSGrass(VSGrassIn input, uint id : SV_VertexID)
{
    const uint blade = id / GRASS_CORNERS;
    const uint corner = id % GRASS_CORNERS;
    const float4 a = GrassDraw((input.seed & 0xffffffu) * 16u + blade);
    const float4 b = GrassDraw((input.seed & 0xffffffu) * 16u + blade + 8u);
    const bool ear = (input.seed & GRASS_EARS) != 0u && blade < 1u + (input.seed & 0x3u) % 3u; // one to three
    const float3 ground = normalize(input.normal.xyz);

    // the root: spread over the tuft by the golden angle, on the plane of the ground
    const float turn = 2.39996 * (float)blade + 6.2831853 * a.x;
    const float out01 = sqrt(((float)blade + 0.5) / 8.0);
    const float2 outward = float2(cos(turn), sin(turn));
    const float2 spread = outward * (out01 * input.shape.z * GRASS_RADIUS);
    const float3 root = input.foot.xyz + float3(spread.x, -dot(spread, ground.xz) / max(ground.y, 0.3), spread.y);
    const float metres = distance(eye, root);
    float height = input.foot.w * (ear ? 1.55 + 0.4 * b.x : lerp(1.1, 0.72, out01) * (0.8 + 0.4 * b.x)) * GrassAlive(input.shape.w, metres, gradeMoment.w);
    const uint moment = StormLook() ? 1 : 0;
    if ((input.seed & GRASS_BED) == 0u)
    {
        height *= GroundGrass(root) > -GRASS_OVER ? 1.0 : 0.0;
    }
    else if (moment == 1)
    {
        height *= (input.seed & GRASS_WILD) != 0u ? 1.0 : GRASS_GROWN;
    }
    else if ((input.seed & GRASS_WILD) != 0u)
    {
        height = 0.0;
    }

    // the bend: with its clump, out of its tuft, a little its own way, down the wind, away from the legs
    const float clump = 6.2831853 * input.shape.x;
    const float2 clumpWay = float2(cos(clump), sin(clump));
    const float own = 6.2831853 * a.y;
    float2 bend = clumpWay * input.shape.y + outward * (0.12 + 0.55 * out01) + float2(cos(own), sin(own)) * 0.16;
    bend *= ear ? 0.45 : 1.0;
    const float heading = waterGlow.z;
    bend += float2(sin(heading), cos(heading)) * GrassWind(WindAt(root.x, root.z, time, heading, gradeMoment.y), time, WindPhase(root.x, root.z) + 3.0 * a.z, metres);
    const float2 fromFeet = root.xz - contact.xz;
    const float feet = length(fromFeet);
    bend += fromFeet / max(feet, 1.0e-3) * GrassPush(feet, contact.y - root.y);

    // the side: across its own way, turned toward the eye where the blade would be seen edge on
    const float2 toEye = normalize(eye.xz - root.xz + 1.0e-4);
    const float2 screen = float2(-toEye.y, toEye.x);
    float2 side = float2(cos(6.2831853 * a.w), sin(6.2831853 * a.w));
    side = dot(side, screen) < 0.0 ? -side : side;
    side = normalize(side + screen * 0.8);
    const float width = GrassWidth(metres, gradeMoment.z, gradeMoment.w) * (0.75 + 0.5 * b.y) * (height > 0.0 ? 1.0 : 0.0);
    const float along = GrassAlong(corner, ear);
    const float3 p = root + GrassCorner(along, side * (0.5 * width * GrassAcross(corner, ear)), height, bend.x, bend.y);

    // the light of the ground at the root; the shadow is asked half way up the blade, or the foot of a stone or a slab would leave a whole tuft dark in the sun
    const float calm = smoothstep(GRASS_CALM_TO, GRASS_CALM_FROM, GRASS_WIDTH / (gradeMoment.z * metres));
    const float3 n = normalize(ground + float3(clumpWay.x, 0.0, clumpWay.y) * (GRASS_CLUMP * input.shape.y * calm));
    Surface s = GroundSurface(root, n, GroundKindColour(GROUND_GRASS, root, moment), 0.0, true);
    s.position.y += 0.5 * height;
    s.shine = 0.0; // no highlight: on the turned normal of a clump it would be a white chip under a lamp
    s.wet = GRASS_WET;
    if (styleMore.z > 0.0)
    {
        s.open = RainOpen(root, ground); // as the ground under it (models.hlsl PSMain)
    }
    float sun;
    const float3 shaded = SurfaceShade(s, sun);
    const float up = along * along * (3.0 - 2.0 * along);
    const float tip = up * calm;
    const float3 v = normalize(eye - root);
    const float3 l = normalize(toLight);
    const float against = saturate(-dot(normalize(float3(v.x, 0.0, v.z)), normalize(float3(l.x, 1.0e-4, l.z)))) * (1.0 - smoothstep(0.5, 0.9, l.y));
    const float warm = saturate(6.0 * (1.0 - lightColor.b / max(lightColor.r, 1.0e-4))); // 1 the sun, 0 the moon
    const float bright = tip * (GRASS_LIGHT + GRASS_TONE * input.normal.w) + along * GRASS_SHADE * (1.0 - sun) * warm;
    const float3 lift = (1.0 + bright * lerp(GRASS_MOONLIT, 1.0, warm)) * lerp(float3(1.0, 1.0, 1.0), GRASS_SUN, tip * warm) * (1.0 - GRASS_DARK * (1.0 - along) * calm);
    const float3 straw = lerp(float3(1.0, 1.0, 1.0), GRASS_EAR, ear ? calm * along * warm : 0.0);
    float3 light = shaded + min(shaded, GRASS_SUNLIT * s.albedo) * (lift * straw - 1.0);
    light += s.albedo * lightColor * (GRASS_THROUGH * sun * tip * against * against);
    if ((int)(gradeParams.z + 0.5) == 3) // (the debug view of the shadow)
    {
        light = float3(sun, sun, sun);
    }

    VSGrassOut output;
    output.worldPosition = p;
    output.position = mul(float4(p, 1.0), viewProjection);
    output.light = light;
    return output;
}

float4 PSGrass(VSGrassOut input) : SV_Target
{
    return float4(ThroughAir(input.light, input.worldPosition, 0.0, input.position.xy, Style()), gradeMoment.x);
}

#endif
