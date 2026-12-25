// character.hlsli - the maths of a character's light (docs/DESIGN.md 6.7): the formulas of VRM 1.0 MToon that the
// pixel shader of a character uses (shaders/character_pass.hlsli), the width of the outline the game draws round a
// figure, and the tights drawn over the skin of its legs. Nothing here reads a resource or a constant buffer, so
// tests/test_mtoon.cpp runs these functions as C++ (through tests/hlsl_shim.h).
//
// MToon in one paragraph (VRMC_materials_mtoon): a surface has two colours painted in VRoid, the lit colour (the base
// colour) and the shade colour. The cosine to the light, moved by the shading shift, picks between them through a
// ramp whose width is set by the toony factor (1 a cut, 0 a soft gradient over the whole sphere). The sky light is
// added on top of the lit colour, partly made the same in every direction (the GI equalization), so a figure keeps
// its painted look instead of turning dark on the side away from the sky. A matcap (a picture of a lit sphere looked
// up by the normal seen from the eye) and a rim (a band along the outline) are added last.

// The ramp of MToon: 0 at or below a, 1 at or above b, a straight line between (a step when b == a).
float MToonLinearStep(float a, float b, float t)
{
    return saturate((t - a) / max(b - a, 1.0e-4f));
}

// How much of the lit colour a point shows (0: all shade colour, 1: all lit colour). `ndl` is the cosine to the light
// (-1 .. 1), `shift` moves the line between light and shade (+: more of the surface lit), `toony` (0 .. 1) is how
// hard the line is: the ramp runs from -1 + toony to 1 - toony, so 0.9 makes it 0.2 wide in cosine and 1 a cut.
float MToonShading(float ndl, float shift, float toony)
{
    return MToonLinearStep(-1.0f + toony, 1.0f - toony, ndl + shift);
}

// The parametric rim of MToon: (1 - N.V + lift) ^ power times its colour, so a band along the outline (where the
// surface is seen edge-on, N.V near 0) that `lift` widens and `power` sharpens.
float3 MToonRim(float ndv, float3 colour, float power, float lift)
{
    return colour * pow(saturate(1.0f - ndv + lift), max(power, 1.0e-5f));
}

// What of the light a figure keeps (6.7): a share, so that the sun and the sky together (`full`, the luminance of both)
// come to no more than `most`. The town is lit for its stone, and at noon it throws twice the light on it that a white
// blouse can show: the blouse, the skin and the lines on both were cut off. Below 0.7 of `most` all of it is kept.
float FigureExposure(float full, float most)
{
    const float knee = 0.7f * most;
    const float over = max(full - knee, 0.0f);
    const float room = max(most - knee, 1.0e-4f);
    return (min(full, knee) + room * over / (over + room)) / max(full, 1.0e-4f);
}

// The light's turn round a head (6.7), 0 from straight ahead .. 1 from straight behind, whichever side it comes from: the
// angle between the way the head looks and the way to the light, both laid flat across the head (`ahead` and `aside`: the
// light's direction along the head's own two axes). tools/skin/faceshade.py keeps at each texel the turn at which it falls
// into the shade.
float FaceTurn(float ahead, float aside)
{
    return acos(clamp(ahead / max(sqrt(ahead * ahead + aside * aside), 1.0e-4f), -1.0f, 1.0f)) / 3.14159265f;
}

// The turn the face is drawn for. While a light goes round the side of the head the edge runs over the middle of the face and
// splits it in two skins, half and half, which no picture is drawn with: the turns from 80 to 144 degrees are passed over
// while the light goes 18, from a shade beside the nose to one over all but the far edge of the cheek.
float FaceTurnShown(float ahead, float aside)
{
    const float turn = FaceTurn(ahead, aside);
    return lerp(min(turn, 0.444f), max(turn, 0.80f), smoothstep(0.52f, 0.62f, turn));
}

// The drawn shade as a cosine for MToonShading, so the ramp's shift and toony mean on the face what they mean elsewhere: 0
// where the light's `turn` is the texel's own (`falls`), growing to each side as a cosine does at its middle.
float FaceCosine(float falls, float turn)
{
    return clamp((falls - turn) * 3.14159265f, -1.0f, 1.0f);
}

// The rim the game gives a figure (6.7): a band of even strength along the outline, `width` wide in 1 - N.V, on the side
// the light comes from (`ndl` the cosine to it), so a figure with the low sun behind it stands off the town. A power, as
// MToon's rim has, fades over the whole form; this has an inner edge, as the drawn one does.
float FigureRim(float ndv, float ndl, float width)
{
    const float across = saturate((1.0f - ndv - (1.0f - width)) / max(0.5f * width, 1.0e-4f));
    const float toward = saturate((ndl + 0.3f) / 0.7f);
    return across * across * (3.0f - 2.0f * across) * toward;
}

// The warm edge of skin between its light and its shade (6.7), where the light comes back out of it reddened: 1 in the
// middle of a ramp `soft` less toony than the skin's own, 0 in the light and in the shade.
float SkinEdge(float ndl, float shift, float toony, float soft)
{
    const float s = MToonShading(ndl, shift, max(toony - soft, 0.0f));
    return 4.0f * s * (1.0f - s);
}

// How much of its painted band of light the hair shows where it faces the way `n`: all of it toward `toward`, none at the
// sides, seen from above. Painted alone it was one even ring round the head. The band begins at the cosine `from` and is
// whole `over` later: a short way ends it at a lock or on a drawn edge, as a lamp or the sun does, a long one spreads it, as
// the sky does.
float HairBand(float3 n, float3 toward, float from, float over)
{
    const float3 a = float3(n.x, 0.0f, n.z);
    const float3 b = float3(toward.x, 0.0f, toward.z);
    const float facing = dot(a, b) / max(length(a) * length(b), 1.0e-4f);
    const float t = saturate((facing - from) / over);
    return t * t * (3.0f - 2.0f * t);
}

// The highlight of straight hair for a light toward `l`, seen along `v`: hair hangs down over the head, and a strand shines where the
// half vector stands square to it, so the band climbs to the crown under a high sun and sinks beside a low one. `stray`: how far this
// lock leans, which breaks the ring; `power`: how thin the band is. None on top, where the locks lie flat and have no way down.
float HairStrand(float3 n, float3 l, float3 v, float stray, float power)
{
    const float3 down = n * n.y - float3(0.0f, 1.0f, 0.0f);
    const float size = length(down);
    const float along = dot(down, normalize(l + v)) / max(size, 1.0e-3f) + stray;
    return smoothstep(0.15f, 0.5f, size) * pow(max(1.0f - along * along, 0.0f), power);
}

// How many times the band of light is lifted in the light `light`: once in daylight, and more as it gets dark, at most
// twice. Lit in proportion the band was gone in the evening, under what the eye tells from the hair beside it.
float HairBandLift(float3 light)
{
    const float grey = dot(light, float3(0.2126f, 0.7152f, 0.0722f));
    return clamp(pow(max(grey, 1.0e-3f), -0.5f), 1.0f, 2.0f);
}

// The light with only `keep` of its hue (0 .. 1): pulled toward its own grey (the luminance, Rec. 709), so its
// brightness stays. 6.7: a figure is only partly tinted by the light of the moment (a sunset), so the skin stays a
// natural skin colour. 1 gives the light back as it is.
float3 LightHue(float3 light, float keep)
{
    const float grey = dot(light, float3(0.2126f, 0.7152f, 0.0722f));
    return float3(grey, grey, grey) + (light - float3(grey, grey, grey)) * keep;
}

// How much of the moment's tint a surface of the colour `base` takes: all of it on white and grey, down to 0.4 on a warm
// colour such as skin. A blue light on skin in the shade made arms blue. Read from the colour and not from the
// material, so the face, the neck and the hands, which are of two materials, cannot part.
float TintTaken(float3 base)
{
    const float warmth = saturate(2.0f * (base.x - base.z) / max(base.x, 1.0e-3f));
    return 1.0f - 0.6f * warmth;
}

// How much of a lamp reaches a figure's surface at the cosine `ndl` to it: all of it on the side toward it, fading to
// none on the side straight away from it, (min(0, N.L) + 1) as MToon fades a light it adds to the main one. Without it
// a lamp would light every side of a figure, the far side in the shade colour.
float LampBackFade(float ndl)
{
    return min(ndl, 0.0f) + 1.0f;
}

// Where the normal `n` looks up a matcap, seen from the eye along `v` (the unit direction from the surface to the eye).
// The picture's axes are the screen's: x = v cross up is the screen's right (this world is left-handed: cross(v,
// (0, 1, 0)) = (-v.z, 0, v.x)), y = x cross v its up. A normal facing the eye reads the middle, one to the right the
// right edge, one upward the TOP row (a texture's v grows downward, so up is subtracted). 0.495 keeps the lookup off
// the very edge, where a matcap's circle ends. Looking straight down (no right) reads the middle.
float2 MatcapUv(float3 n, float3 v)
{
    const float3 side = float3(-v.z, 0.0f, v.x);
    const float3 x = side / max(length(side), 1.0e-4f);
    const float3 y = cross(x, v);
    return float2(0.5f + dot(x, n) * 0.495f, 0.5f - dot(y, n) * 0.495f);
}

// How far (metres) the outline pushes a vertex out along its normal at `depth` metres from the eye (along the view):
// `perMetre` metres per metre of depth (render/CharacterLook.h MakeToonConstants: the width in pixels of a picture
// 1080 lines high, through the field of view), times `widthMask` (0 .. 1: the G of VRoid's outline width texture).
// The perspective divides a length by the depth, so a length that grows with the depth keeps one width on the screen
// near and far: this is the distance compensation of 6.7.
float OutlineWidth(float depth, float perMetre, float widthMask)
{
    return max(depth, 0.0f) * perMetre * saturate(widthMask);
}

// The tights (6.7), drawn over the body's skin where its mask says (tools/skin/tights.py: R where the tights are, G how
// much the stretch thins them), mixed with the skin under them by this opacity. Facing the eye the skin shows through;
// toward the leg's edges the eye looks slantwise through the thin layer, along a path 1 / N.V times as long, and the
// tights close over the skin: the share that passes straight through, 1 - sheer, is taken to that power, so the
// opacity is 1 - (1 - sheer)^(1 / N.V). It is `sheer` (`facing`, thinned by the stretch) at N.V = 1, and smooth where
// the leg faces the eye (its slope there is finite), so no crease runs down the leg's middle. Toward the silhouette
// it bends over to `edge`, the most a thin layer closes (as its denier says): closed to 1 there, the leg's rim turned
// into a band of the bare thread's colour, a black ring around the leg. The bend is a soft knee: the slant path as it
// is up to the knee, 2 * edge - 1 (as far under edge as edge is under 1), and above it the gap left to edge shrinks by
// e for every `gap` the slant path rises, so it leaves the knee at the slope it came with and never quite reaches edge
// (within e^-2 of the gap at the silhouette). A plain min(path, edge) stopped with a corner, a line on each side of the
// leg that followed the camera. The knee is raised to `sheer` when that is higher, so the leg facing the eye keeps
// its opacity exactly (ReadCharacterLook keeps `facing` at or under edge).
float TightsOpacity(float ndv, float thinning, float facing, float stretch, float edge)
{
    const float sheer = saturate(facing * (1.0f - stretch * saturate(thinning)));
    // at the silhouette N.V reaches 0 and 1 / 0 is no number; 0.01 is a path 100 layers long, already closed to the eye
    const float minNdv = 0.01f;
    const float path = 1.0f - pow(1.0f - sheer, 1.0f / max(ndv, minNdv));
    // sheer at or above edge leaves no room to bend: the knee at edge, the gap kept just above 0, the leg held at edge
    const float knee = min(max(sheer, 2.0f * edge - 1.0f), edge);
    const float gap = max(edge - knee, 1.0e-4f);
    return path <= knee ? path : edge - gap * exp(-(path - knee) / gap);
}

// What of the skin's light comes through the tights, channel by channel, where their opacity is `opacity`: the share that
// passes, 1 - opacity, taken to a power for each channel (`absorb`; 1 1 1: a grey veil, the skin only darker). Red comes
// through best and green least, so the skin under them is rosier than bare skin, and the deeper the layer the more so: a
// dusky red toward the leg's edge before it closes. A tint multiplied on would be the same at every depth. No cover lets
// all through and a full one nothing, whatever the powers.
float3 TightsThrough(float opacity, float3 absorb)
{
    const float passes = saturate(1.0f - opacity);
    return float3(pow(passes, absorb.x), pow(passes, absorb.y), pow(passes, absorb.z));
}

// The sheen of nylon: a thin highlight down the leg. The threads run along it (`along`, unit) and smear a highlight
// along them, so the leg shines like a polished cylinder: as a line down its length, where the normal `n` faces the
// part of the half vector (between the light `l` and the eye `v`) that lies across the threads. The line is `power` as
// thin and as strong as that part is long: none for a half vector along the threads.
float TightsSheen(float3 n, float3 along, float3 l, float3 v, float power)
{
    const float3 h = normalize(l + v);
    const float3 across = h - along * dot(along, h);
    const float size = length(across);
    return size * pow(saturate(dot(n, across) / max(size, 1.0e-4f)), power);
}

// How much of that sheen the cloth gives where it is stretched by `stretch` (the mask's G): cloth drawn tight over a thigh is smooth
// and shines, the slack of it at the shin and the ankle a third as much.
float TightsTaut(float stretch)
{
    return lerp(0.35f, 1.0f, smoothstep(0.1f, 0.6f, stretch));
}

// How tight the cloth is where the mask paints it `painted` tight, `up` metres above the knee at rest, with the knee bent by `bend`
// (0 .. 1): round the knee it is slacker on a straight leg and tighter on a bent one, elsewhere as painted.
float TightsDrawn(float painted, float up, float bend)
{
    const float near = exp(-(up * up) / (0.12f * 0.12f));
    return saturate(painted * (1.0f + near * lerp(-0.45f, 0.6f, bend)));
}

// The dye of the knit where it is `drawn`: slack loops lie on each other and look deeper, drawn ones lie flat and show a paler, greyer
// thread. It is the cloth's own colour; the skin that shows through more there is TightsOpacity's.
float3 TightsDye(float3 dye, float drawn)
{
    const float grey = dot(dye, float3(0.2126f, 0.7152f, 0.0722f));
    const float taut = smoothstep(0.1f, 0.8f, drawn);
    return lerp(dye * 0.75f, lerp(dye, float3(grey, grey, grey), 0.9f) * 1.5f, taut);
}

// How thin the sheen is there, times its power: a wide soft one on slack cloth, whose threads lie all ways, a narrow one on tight cloth.
float TightsNarrow(float drawn)
{
    return lerp(0.5f, 1.5f, smoothstep(0.1f, 0.8f, drawn));
}

// The whole gloss of the threads for one light: the line (TightsSheen) and, a third as strong and five times as broad, the light the
// inner loops of the knit scatter, which turns with the leg where the line has already left it.
float TightsGloss(float3 n, float3 along, float3 l, float3 v, float power)
{
    return 0.8f * TightsSheen(n, along, l, v, power) + 0.3f * TightsSheen(n, along, l, v, 0.2f * power);
}

// The sheens of all lights together, held under `most`: up to half of it they are added as they are, above it they
// bend toward it, so a second lamp makes the line a little brighter and ten of them never a white stripe. The colour is
// kept: all three channels are scaled by the same share.
float3 SheenTogether(float3 sheen, float most)
{
    const float all = dot(sheen, float3(0.2126f, 0.7152f, 0.0722f));
    const float knee = 0.5f * most;
    if (all <= knee || all <= 0.0f)
    {
        return sheen;
    }
    return sheen * ((most - knee * exp(-(all - knee) / max(knee, 1.0e-6f))) / all);
}

// The weave close up, drawn as a soft checkerboard that reads as the grain of the threads at its size: sin(u) sin(v)
// at `scale` periods to a unit of the texture each way, so 2 * scale cells, 1 + amount in the middle of a light cell
// and 1 - amount in the middle of a dark one; its average is 1. `footprint`: its finest stripes to a pixel
// (TightsFootprint); a stripe under 4 pixels starts to fade and one under 2 is gone, where it would only flicker as
// moire.
float TightsWeave(float2 uv, float scale, float amount, float footprint)
{
    const float tau = 6.2831853f;
    const float threads = sin(tau * uv.x * scale) * sin(tau * uv.y * scale); // -1 a dark cell .. 1 a light one
    const float fade = saturate((0.5f - footprint) / 0.25f);
    return 1.0f + amount * fade * threads;
}

// The finest stripes of the weave on the screen, as stripes to a pixel, from the change of uv * scale over one pixel
// across (dx) and down (dy). sin(a) sin(b) is half of cos(a - b) - cos(a + b): two sets of diagonal stripes, whose
// phase moves with u - v and u + v, finer on the screen than the threads by up to the square root of 2, and finer
// still where the texture's two axes run the same way on the screen. A thread measured along each axis alone (fwidth
// of u and of v) misses them, and they shimmer while the weave is still shown.
float TightsFootprint(float2 dx, float2 dy)
{
    const float plusX = dx.x + dx.y;
    const float plusY = dy.x + dy.y;
    const float minusX = dx.x - dx.y;
    const float minusY = dy.x - dy.y;
    return max(sqrt(plusX * plusX + plusY * plusY), sqrt(minusX * minusX + minusY * minusY));
}

// The tights' cover with the weave (TightsWeave, of the same `amount`): the opacity times the weave, its swing about
// the opacity made no larger than the room left under 1. Where it fits (an opacity up to 1 / (1 + amount)) the cover
// is the opacity times the weave; nearer the leg's edge the swing shrinks to the room, so no crest is cut off at 1,
// the average cover stays the opacity and an opacity of 1 stays 1.
float TightsCover(float opacity, float weave, float amount)
{
    const float scale = min(opacity, (1.0f - opacity) / max(amount, 1.0e-4f));
    return opacity + (weave - 1.0f) * scale;
}

// The toony of the sun's ramp (MToonShading) under the tights: the material's own `toony` where the mask's `cover` is
// 0, at most `soft` where it is 1, and between them along the mask's soft border. VRoid's skin has toony 0.9, a ramp
// 0.2 wide in cosine; on a leg, a round surface, a low sun lays that step down its side as a line that shows through
// the tights. `soft` 0.5 widens the ramp to 1.0 in cosine, a shading round the leg; the clothes and the face keep
// their cut.
float TightsToony(float toony, float soft, float cover)
{
    return lerp(toony, min(toony, soft), saturate(cover));
}
