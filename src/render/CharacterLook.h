#pragma once

// CharacterLook.h - what the game adds to the MToon look of a character (docs/DESIGN.md 6.7): the outline it draws
//                   round a figure and how much of the hue of the light a figure takes, [character] in the config
//                   (read again on F5); and the constants of one character material for the GPU (cbuffer Toon of
//                   shaders/character_pass.hlsli), made from the cooked MToon values (render/SkinModel.h SkinToon).
// Header only, no D3D: tests/test_mtoon.cpp checks it.
#include "core/Config.h"
#include "render/SkinModel.h"

#include <algorithm>
#include <cmath>
#include <cstddef>

namespace dl
{

/// [character] of the config. The rest of a figure's look is the author's, set in VRoid and cooked with the model.
struct CharacterLook
{
    float outlinePixels = 1.75f; ///< UNITS: pixels of a picture 1080 lines high (a taller picture: as many times more)
    float outlineShade = 0.55f;  ///< 0 .. 1: the line's colour is the lit colour under it times this
    float lightHue = 0.6f;       ///< 0 .. 1: how much of the hue of the light (sun, moon, sky, lamps) a body takes
    float faceLightHue = 0.3f;   ///< the same for the face (Shading::Face), so the skin stays a natural colour
};

inline float CharacterClamp(float v, float lo, float hi, float fallback)
{
    return std::isfinite(v) ? std::clamp(v, lo, hi) : fallback;
}

/// [character] outline_px, outline_shade, light_hue and face_light_hue; a missing key keeps its default, nonsense is
/// pulled into its range.
inline CharacterLook ReadCharacterLook(const Config& c)
{
    const CharacterLook d{};
    CharacterLook s;
    s.outlinePixels =
        CharacterClamp(c.GetFloat("character", "outline_px", d.outlinePixels), 0.0f, 8.0f, d.outlinePixels);
    s.outlineShade =
        CharacterClamp(c.GetFloat("character", "outline_shade", d.outlineShade), 0.0f, 1.0f, d.outlineShade);
    s.lightHue = CharacterClamp(c.GetFloat("character", "light_hue", d.lightHue), 0.0f, 1.0f, d.lightHue);
    s.faceLightHue =
        CharacterClamp(c.GetFloat("character", "face_light_hue", d.faceLightHue), 0.0f, 1.0f, d.faceLightHue);
    return s;
}

/// The toon textures of an MToon material in the order they are bound, t8 .. t12 (KEEP IN SYNC with
/// shaders/character_pass.hlsli).
enum ToonSlot : std::size_t
{
    kToonShade = 0,    ///< t8, sRGB: times the shade colour
    kToonNormal,       ///< t9, linear: the normal map
    kToonEmissive,     ///< t10, sRGB: times the emissive colour (the hair's highlight)
    kToonMatcap,       ///< t11, sRGB: the matcap
    kToonOutlineWidth, ///< t12, linear: its G times the outline's width (also read by VSOutline)
    kToonSlots
};

/// KEEP IN SYNC: cbuffer Toon in shaders/character_pass.hlsli, field for field (six float4).
struct ToonConstants
{
    float shade[4]; ///< rgb: the shade colour (times the shade texture); a: the shading shift
    /// x: the shading toony; y: the GI equalization; z: the normal map's scale (0: none); w: the hue kept
    float step[4];
    float emissive[4]; ///< rgb: the emissive colour (times its texture), lit as a highlight; a: unused
    float matcap[4];   ///< rgb: the matcap colour (0: no matcap texture); a: the rim's lighting mix
    float rim[4];      ///< rgb: the parametric rim colour; a: its Fresnel power
    float outline[4];  ///< x: the rim lift; y: the outline's metres per metre of depth (0: none); z: the line's shade
};
static_assert(sizeof(ToonConstants) == 96, "cbuffer Toon: six float4");

/// Whether the game draws its outline round a material (6.7): every MToon material that is not blended (the eyes,
/// brows and lashes are), and of the face's materials (Shading::Face) only those with VRoid's outline width texture:
/// that texture keeps the line to the jaw, and the mouth and the white of the eye, which have none, get no line.
/// VRoid's own outline mode is not asked: the game draws its own line round every figure (6.7).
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
/// white texel in its place, so the matcap's colour and the normal map's scale go to 0 instead), the hue of the light
/// it keeps (the face's or the body's), and the outline (0 wide when DrawsOutline says no).
inline ToonConstants MakeToonConstants(const SkinToon& toon, Shading shading, const CharacterLook& look,
                                       float outlinePerMetre)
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
    // the face is lit with the normals of a sphere (render/SkinModel.h SkinFace): a normal map would put its creases back
    k.step[2] = (toon.normalTexture.empty() || face) ? 0.0f : toon.normalScale;
    k.step[3] = face ? look.faceLightHue : look.lightHue;
    k.matcap[3] = toon.rimLightingMix;
    k.rim[3] = toon.rimFresnelPower;
    k.outline[0] = toon.rimLift;
    k.outline[1] = DrawsOutline(toon, shading) ? outlinePerMetre : 0.0f;
    k.outline[2] = look.outlineShade;
    return k;
}

} // namespace dl
