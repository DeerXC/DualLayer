#pragma once

// Material.h - how a surface drawn with a texture looks: its base colour (a texture times a factor), whether it is cut
//              out where the texture is clear, and whether both of its sides are drawn. The fields follow the material
//              of glTF (baseColorTexture, baseColorFactor, alphaMode MASK, alphaCutoff, doubleSided), so the cooker of
//              the characters (engine step 3) can copy them across. Plain data: no Direct3D; render/Models draws it.
// File:    a material is a [section] of an ini file read by core/Config (data/test/materials.ini):
//            base_color        = data/test/checker.png   the texture (sRGB); none: white
//            base_color_factor = 1 1 1 1                 multiplies the texture: linear rgb and alpha
//            alpha             = opaque | cutout         cutout: a pixel whose alpha is below alpha_cutoff is not drawn
//            alpha_cutoff      = 0.5                     0 .. 1
//            double_sided      = true                    both sides drawn and lit (a leaf, hair); default false
// UNITS: none (colours are linear 0 .. 1, as in glTF; the texture itself is sRGB).
#include "core/Config.h"
#include "render/MeshData.h"

#include <string>

namespace dl
{

enum class AlphaMode
{
    Opaque, ///< alpha is ignored
    Cutout, ///< a pixel whose alpha is below the cutoff is thrown away (glTF MASK): hair, lashes, leaves
};

struct Material
{
    std::string baseColorTexture;               ///< a path relative to the working folder; empty: white
    float baseColorFactor[4] = {1, 1, 1, 1};    ///< linear rgb and alpha, times the texture
    AlphaMode alphaMode = AlphaMode::Opaque;
    float alphaCutoff = 0.5f;                   ///< 0 .. 1, used by Cutout only
    bool doubleSided = false;                   ///< false: the back faces are culled
};

/// "opaque" or "cutout" (small letters) into `out`. False for anything else, `out` unchanged.
bool ParseAlphaMode(const std::string& text, AlphaMode& out);

/// The material of [section] in `config`. False, with `error` saying why, when the section has none of the keys, the
/// factor is not four numbers, the alpha mode is unknown or the cutoff is outside 0 .. 1; `out` is then unchanged.
bool ReadMaterial(const Config& config, const std::string& section, Material& out, std::string& error);

/// A shape drawn with a material (render/Models.h SetMaterialModels): the shape, its material and its place.
/// World matrix: Scale * RotationY(yaw) * Translation, as scene::SceneObject without the tilt.
struct MaterialModel
{
    TexturedShape shape = TexturedShape::Cube;
    int material = 0;                   ///< what Models::AddMaterial returned
    float position[3] = {0, 0, 0};      ///< UNITS: metres, the centre
    float scale[3] = {1, 1, 1};         ///< UNITS: metres (a shape is 1 m big)
    float yaw = 0.0f;                   ///< radians, round Y
    unsigned layerMask = 3;             ///< the moments it is in: A = 1, B = 2 (scene/SceneData.h)
};

} // namespace dl
