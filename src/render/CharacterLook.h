#pragma once

// CharacterLook.h - what the game adds to the MToon look of a character (docs/DESIGN.md 6.7): the outline it draws
//                   round a figure and how much of the hue of the light a figure takes, [character] in the config, and
//                   the tights it draws over the legs, [tights], and the skirt, [skirt] (all read again on
//                   F5); and the constants of one
//                   character material for the GPU (cbuffer Toon of shaders/character_pass.hlsli), made from the
//                   cooked MToon values (render/SkinModel.h SkinToon).
// Header only, no D3D: tests/test_mtoon.cpp checks it.
#include "render/LightingSet.h"
#include "core/Config.h"
#include "render/SkinModel.h"
#include "render/Skirt.h"
#include "render/Wet.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <sstream>
#include <string>

namespace dl
{

/// [tights] of the config: the tights drawn over a body whose material has their mask (SkinToon maskTexture; the
/// formulas: TightsOpacity, TightsSheen and TightsWeave in shaders/character.hlsli). The defaults are the material the
/// author chose, the same as the shipped config's; tests/test_mtoon.cpp holds both.
struct TightsLook
{
    float colour[3] = {0.024f, 0.021f, 0.023f}; ///< linear: the thread's colour in full light
    /// > 0: how fast the layer takes red, green and blue of the skin's light (TightsThrough; 1 1 1 a grey veil)
    float absorb[3] = {0.97f, 1.04f, 1.00f};
    float hue = 0.6f;          ///< 0 .. 1: how much of its hue the skin keeps seen through them (0: grey)
    float shade = 0.65f;       ///< 0 .. 1: the colour of the thread in the shade, as a share of `colour`
    float facing = 0.78f;    ///< 0 .. 1: their opacity where the leg faces the eye (the rest is skin showing through)
    float edge = 0.95f;      ///< 0 .. 1: the most they close toward the leg's edge, where the eye looks slantwise
    float stretch = 0.5f;     ///< 0 .. 1: how much the mask's G (the stretch) takes off the facing opacity
    float sheen = 0.22f;       ///< 0 ..: the highlight along the leg, a share of the light of each source
    float sheenPower = 20.0f;  ///< how thin that highlight is
    float weave = 0.12f;       ///< 0 .. 1: how much the weave moves the opacity close up
    float weaveScale = 600.0f; ///< threads to a unit of the body texture (about 3 mm apart on VRoid's legs)
    /// 0 .. 1: the most toony of the sun's ramp on the legs under them (TightsToony); the rest of the body keeps its
    /// own
    float toony = 0.5f;
};

/// [character] of the config. The rest of a figure's look is the author's, set in VRoid and cooked with the model.
struct CharacterLook
{
    float outlinePixels = 1.75f; ///< UNITS: pixels of a picture 1080 lines high (a taller picture: as many times more)
    float outlineShade = 0.55f;  ///< 0 .. 1: the line's colour is the lit colour under it times this
    float rim = 0.42f;      ///< 0 ..: the band of light along the outline toward the light, a share of that light
    float rimWidth = 0.35f; ///< 0 .. 1: its width, in 1 - N.V
    float skinEdge = 0.12f; ///< 0 ..: the red added where skin turns from light to shade, a share of the light
    TightsLook tights;   ///< [tights]
    SkirtSettings skirt; ///< [skirt] (render/Skirt.h)
    WetLook wet;         ///< [wet] (render/Wet.h)
};

inline float CharacterClamp(float v, float lo, float hi, float fallback)
{
    return std::isfinite(v) ? std::clamp(v, lo, hi) : fallback;
}

/// Exactly three numbers of `text` into `out` ("0.01 0.01 0.012"); false, `out` unchanged, for anything else.
inline bool CharacterThree(const std::string& text, float out[3])
{
    std::istringstream in(text);
    float v[3];
    std::string rest;
    if (!(in >> v[0] >> v[1] >> v[2]) || (in >> rest))
    {
        return false;
    }
    for (int i = 0; i < 3; ++i)
    {
        out[i] = v[i];
    }
    return true;
}

/// [character] outline_px, outline_shade, rim, rim_width and skin_edge, and [tights] (TightsLook's fields: colour and absorb as three numbers,
/// hue, shade, facing, edge, stretch, sheen, sheen_power, weave, weave_scale, toony); a missing key keeps its default,
/// nonsense is pulled into its range, and a colour that is not three numbers keeps the default. A `facing` above
/// `edge` is lowered to `edge`, and `warning` (when given) says so: TightsOpacity would hold the whole leg
/// at `edge`, and the thinning by stretch above it would be lost unseen. "" in `warning` when nothing was lowered.
inline CharacterLook ReadCharacterLook(const Config& c, std::string* warning = nullptr)
{
    const CharacterLook d{};
    CharacterLook s;
    s.outlinePixels =
        CharacterClamp(c.GetFloat("character", "outline_px", d.outlinePixels), 0.0f, 8.0f, d.outlinePixels);
    s.outlineShade =
        CharacterClamp(c.GetFloat("character", "outline_shade", d.outlineShade), 0.0f, 1.0f, d.outlineShade);
    s.rim = CharacterClamp(c.GetFloat("character", "rim", d.rim), 0.0f, 4.0f, d.rim);
    s.rimWidth = CharacterClamp(c.GetFloat("character", "rim_width", d.rimWidth), 0.0f, 1.0f, d.rimWidth);
    s.skinEdge = CharacterClamp(c.GetFloat("character", "skin_edge", d.skinEdge), 0.0f, 1.0f, d.skinEdge);
    const TightsLook& dt = d.tights;
    TightsLook& t = s.tights;
    float colour[3];
    if (CharacterThree(c.GetString("tights", "colour", ""), colour))
    {
        for (int i = 0; i < 3; ++i)
        {
            t.colour[i] = CharacterClamp(colour[i], 0.0f, 1.0f, dt.colour[i]);
        }
    }
    float absorb[3];
    if (CharacterThree(c.GetString("tights", "absorb", ""), absorb))
    {
        for (int i = 0; i < 3; ++i)
        {
            t.absorb[i] = CharacterClamp(absorb[i], 0.25f, 4.0f, dt.absorb[i]);
        }
    }
    t.hue = CharacterClamp(c.GetFloat("tights", "hue", dt.hue), 0.0f, 1.0f, dt.hue);
    t.shade = CharacterClamp(c.GetFloat("tights", "shade", dt.shade), 0.0f, 1.0f, dt.shade);
    t.facing = CharacterClamp(c.GetFloat("tights", "facing", dt.facing), 0.0f, 1.0f, dt.facing);
    t.edge = CharacterClamp(c.GetFloat("tights", "edge", dt.edge), 0.0f, 1.0f, dt.edge);
    if (warning != nullptr)
    {
        warning->clear();
    }
    if (t.facing > t.edge)
    {
        if (warning != nullptr)
        {
            std::ostringstream text;
            text << "[tights] facing " << t.facing << " is above edge " << t.edge << ": lowered to " << t.edge;
            *warning = text.str();
        }
        t.facing = t.edge;
    }
    t.stretch = CharacterClamp(c.GetFloat("tights", "stretch", dt.stretch), 0.0f, 1.0f, dt.stretch);
    const SkirtSettings& dk = d.skirt;
    SkirtSettings& k = s.skirt;
    k.hang = CharacterClamp(c.GetFloat("skirt", "hang", dk.hang), 0.0f, 1.0f, dk.hang);
    k.swing = CharacterClamp(c.GetFloat("skirt", "swing", dk.swing), 0.1f, 10.0f, dk.swing);
    k.damping = CharacterClamp(c.GetFloat("skirt", "damping", dk.damping), 0.05f, 0.99f, dk.damping);
    k.trail = CharacterClamp(c.GetFloat("skirt", "trail", dk.trail), 0.0f, 0.8f, dk.trail);
    k.even = CharacterClamp(c.GetFloat("skirt", "even", dk.even), 0.0f, 200.0f, dk.even);
    k.inertia = CharacterClamp(c.GetFloat("skirt", "inertia", dk.inertia), 0.0f, 1.0f, dk.inertia);
    k.air = CharacterClamp(c.GetFloat("skirt", "air", dk.air), 0.0f, 0.5f, dk.air);
    k.clearance = CharacterClamp(c.GetFloat("skirt", "clearance", dk.clearance), 0.0f, 0.05f, dk.clearance);
    WetLook& w = s.wet;
    w.amount = CharacterClamp(c.GetFloat("wet", "amount", w.amount), 0.0f, 1.0f, w.amount);
    w.soakSeconds = CharacterClamp(c.GetFloat("wet", "soak_seconds", w.soakSeconds), 0.1f, 600.0f, w.soakSeconds);
    w.drySeconds = CharacterClamp(c.GetFloat("wet", "dry_seconds", w.drySeconds), 0.1f, 600.0f, w.drySeconds);
    w.beads = c.GetBool("wet", "beads", w.beads) && c.GetString("render", "quality", "high") != "low";
    const char* const finishes[kFinishes] = {"cloth", "skin", "hair", "leather"};
    for (int i = 0; i < kFinishes; ++i)
    {
        WetFinish& f = w.finish[i];
        float three[3] = {f.dark, f.gloss, f.power};
        CharacterThree(c.GetString("wet", finishes[i], ""), three);
        f = {CharacterClamp(three[0], 0.0f, 1.0f, f.dark), CharacterClamp(three[1], 0.0f, 4.0f, f.gloss), CharacterClamp(three[2], 1.0f, 512.0f, f.power)};
    }
    t.sheen = CharacterClamp(c.GetFloat("tights", "sheen", dt.sheen), 0.0f, 4.0f, dt.sheen);
    t.sheenPower = CharacterClamp(c.GetFloat("tights", "sheen_power", dt.sheenPower), 1.0f, 512.0f, dt.sheenPower);
    t.weave = CharacterClamp(c.GetFloat("tights", "weave", dt.weave), 0.0f, 1.0f, dt.weave);
    t.weaveScale = CharacterClamp(c.GetFloat("tights", "weave_scale", dt.weaveScale), 1.0f, 8192.0f, dt.weaveScale);
    t.toony = CharacterClamp(c.GetFloat("tights", "toony", dt.toony), 0.0f, 1.0f, dt.toony);
    return s;
}

/// The toon textures of an MToon material: the first five bound in order at t8 .. t12, the tights' mask at t14 (t13
/// is the face's moves, render/ModelsSkinned.cpp). KEEP IN SYNC with shaders/character_pass.hlsli.
enum ToonSlot : std::size_t
{
    kToonShade = 0,    ///< t8, sRGB: times the shade colour
    kToonNormal,       ///< t9, linear: the normal map
    kToonEmissive,     ///< t10, sRGB: times the emissive colour (the hair's highlight)
    kToonMatcap,       ///< t11, sRGB: the matcap
    kToonOutlineWidth, ///< t12, linear: its G times the outline's width (also read by VSOutline)
    kToonMask,         ///< t14, linear: the body's tights (R where, G thinned by stretch) or the face's drawn shade (R)
    kToonSlots
};

/// KEEP IN SYNC: cbuffer Toon in shaders/character_pass.hlsli, field for field (thirteen float4).
struct ToonConstants
{
    float shade[4]; ///< rgb: the shade colour (times the shade texture); a: the shading shift
    /// x: the shading toony; y: the GI equalization; z: the normal map's scale (0: none); w: what the wet leaves of the colour (Wet.h)
    float step[4];
    /// rgb: the emissive colour (times its texture), lit as a highlight; a: the most toony of the sun's ramp under
    /// the tights ([tights] toony; its own float4's spare w, so no float4 more)
    float emissive[4];
    float matcap[4];   ///< rgb: the matcap colour (0: no matcap texture); a: the rim's lighting mix
    float rim[4];      ///< rgb: the parametric rim colour; a: its Fresnel power
    float outline[4];  ///< x: the rim lift; y: the outline's metres per metre of depth (0: none); z: the line's shade; w: free
    float tights[4];   ///< rgb: the tights' colour; a: 1 where the material has their mask, 0 none
    /// x: their opacity facing the eye; y: the most they close at the edge; z: the stretch's share; w: the shade's
    /// share of the colour
    float tightsShape[4];
    /// x: the sheen; y: its power; z: the weave; w: threads to a unit of the texture
    float tightsFibre[4];
    /// x: the rim's strength (0 on the face, whose sphere would ring the cheeks, and on the hair, where every strand
    /// had one: a tangle of grey threads); y: its width; z: the skin's warm edge
    /// (0: no skin); w: 1 where the emission is the hair's band
    float figure[4];
    /// the light of the moment on a figure (LightingSet): x: the most of the sun and the sky; y: the most of the lamps;
    /// z: the hue kept; w: the gloss of the film when wet
    float moment[4];
    float tint[4]; ///< rgb: the hue the sun and the sky take on a figure, of luminance 1, so it changes no brightness; w: the power of that gloss
    float tightsAbsorb[4]; ///< rgb: how fast the tights take each channel of the skin's light (TightsThrough); a: the hue kept of it
};
static_assert(sizeof(ToonConstants) == 208, "cbuffer Toon: thirteen float4");

/// Whether the game draws its outline round a material (6.7): every MToon material that is not blended (the eyes,
/// brows and lashes are), and of the face's materials (Shading::Face) only those with VRoid's outline width texture:
/// that texture keeps the line to the jaw, and the mouth and the white of the eye, which have none, get no line.
/// VRoid's own outline mode is not asked: the game draws its own line, and round Nagi alone (Models::SetSkinnedOutline).
inline bool DrawsOutline(const SkinToon& toon, Shading shading)
{
    if (!toon.mtoon || toon.blend)
    {
        return false;
    }
    return shading != Shading::Face || !toon.outlineWidthTexture.empty();
}

/// The outline's width in metres per metre of depth (OutlineWidth in shaders/character.hlsli): `pixels` of a picture
/// 1080 lines high through a projection whose y scale is `projectionY` (_22 = 1 / tan(half the vertical field of
/// view)). The picture is 2 d / projectionY metres tall at depth d, so a pixel of H lines is 2 d / (projectionY H)
/// metres, and pixels * H / 1080 of them are 2 d pixels / (projectionY 1080): the lines H fall out, and the line keeps
/// its share of the picture at any size of the window.
inline float OutlinePerMetre(float pixels, float projectionY)
{
    return projectionY > 0.0f ? 2.0f * pixels / (projectionY * 1080.0f) : 0.0f;
}

/// The constants of one material: the cooked MToon values, a texture that is missing counted as none (the GPU binds a
/// white texel in its place, so the matcap's colour and the normal map's scale go to 0 instead), what the moment `light`
/// gives a figure (its figure_ keys, the same for the face and the body: a share of its own for the face left a seam at
/// the jaw), and the outline (0 wide when DrawsOutline says no).
inline ToonConstants MakeToonConstants(const SkinToon& toon, Shading shading, const CharacterLook& look,
                                       const LightingSet& light, float outlinePerMetre, Finish finish = Finish::Cloth)
{
    ToonConstants k{};
    const bool face = shading == Shading::Face;
    for (int i = 0; i < 3; ++i)
    {
        k.shade[i] = toon.shadeColour[i];
        k.emissive[i] = toon.emissive[i];
        k.matcap[i] = toon.matcapTexture.empty() ? 0.0f : toon.matcap[i];
        k.rim[i] = toon.rimColour[i];
    }
    k.shade[3] = toon.shadingShift;
    k.step[0] = toon.shadingToony;
    k.step[1] = toon.giEqualization;
    // the face is lit by the normals of a sphere (render/SkinModel.h SkinFace): a normal map would add its creases
    k.step[2] = (toon.normalTexture.empty() || face) ? 0.0f : toon.normalScale;
    k.matcap[3] = toon.rimLightingMix;
    k.rim[3] = toon.rimFresnelPower;
    k.outline[0] = toon.rimLift;
    k.outline[1] = DrawsOutline(toon, shading) ? outlinePerMetre : 0.0f;
    k.outline[2] = look.outlineShade;
    k.moment[0] = light.figureLight;
    k.moment[1] = light.figureLamps;
    k.moment[2] = light.figureHue;
    const WetFinish& wet = look.wet.finish[static_cast<int>(finish)];
    k.step[3] = wet.dark;
    k.moment[3] = wet.gloss;
    k.tint[3] = wet.power;
    const float* tint = light.figureTint;
    const float luma = std::max(0.2126f * tint[0] + 0.7152f * tint[1] + 0.0722f * tint[2], 1.0e-3f);
    for (int i = 0; i < 3; ++i)
    {
        k.tint[i] = tint[i] / luma;
    }
    // the tights: only on a material with their mask (the body's skin); a mask that could not be read counts as none
    const TightsLook& t = look.tights;
    for (int i = 0; i < 3; ++i)
    {
        k.tights[i] = t.colour[i];
        k.tightsAbsorb[i] = t.absorb[i];
    }
    k.tightsAbsorb[3] = t.hue;
    k.tights[3] = toon.maskTexture.empty() || face ? 0.0f : 1.0f;
    k.tightsShape[0] = t.facing;
    k.tightsShape[1] = t.edge;
    k.tightsShape[2] = t.stretch;
    k.tightsShape[3] = t.shade;
    k.tightsFibre[0] = t.sheen;
    k.tightsFibre[1] = t.sheenPower;
    k.tightsFibre[2] = t.weave;
    k.tightsFibre[3] = t.weaveScale;
    k.emissive[3] = t.toony;
    k.figure[1] = look.rimWidth;
    k.figure[2] = face || !toon.maskTexture.empty() ? look.skinEdge : 0.0f;
    k.figure[3] = toon.emissive[0] + toon.emissive[1] + toon.emissive[2] > 0.0f ? 1.0f : 0.0f;
    k.figure[0] = face || k.figure[3] > 0.0f ? 0.0f : look.rim * light.figureRim;
    return k;
}

} // namespace dl
