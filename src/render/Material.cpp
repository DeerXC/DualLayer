// Material.cpp - a material read from a section of an ini file (render/Material.h).
#include "render/Material.h"

#include <sstream>

namespace dl
{

bool ParseAlphaMode(const std::string& text, AlphaMode& out)
{
    if (text == "opaque")
    {
        out = AlphaMode::Opaque;
        return true;
    }
    if (text == "cutout")
    {
        out = AlphaMode::Cutout;
        return true;
    }
    return false;
}

bool ParseShading(const std::string& text, Shading& out)
{
    static const struct
    {
        const char* name;
        Shading shading;
    } kNames[] = {{"town", Shading::Town}, {"character", Shading::Character}, {"face", Shading::Face}};
    for (const auto& entry : kNames)
    {
        if (text == entry.name)
        {
            out = entry.shading;
            return true;
        }
    }
    return false;
}

bool ReadMaterial(const Config& config, const std::string& section, Material& out, std::string& error)
{
    static const char* const kKeys[] = {"base_color", "base_color_factor", "alpha", "alpha_cutoff", "double_sided", "shading"};
    bool any = false;
    for (const char* key : kKeys)
    {
        any = any || config.Has(section, key);
    }
    if (!any)
    {
        error = "no material [" + section + "]";
        return false;
    }
    Material material; // every field at its default until the file says otherwise
    material.baseColorTexture = config.GetString(section, "base_color", "");
    if (config.Has(section, "base_color_factor"))
    {
        std::istringstream numbers(config.GetString(section, "base_color_factor", ""));
        float extra = 0.0f;
        for (float& value : material.baseColorFactor)
        {
            numbers >> value;
        }
        if (numbers.fail() || (numbers >> extra))
        {
            error = "[" + section + "] base_color_factor: four numbers (r g b a)";
            return false;
        }
    }
    const std::string alpha = config.GetString(section, "alpha", "opaque");
    if (!ParseAlphaMode(alpha, material.alphaMode))
    {
        error = "[" + section + "] alpha: opaque or cutout, not '" + alpha + "'";
        return false;
    }
    material.alphaCutoff = config.GetFloat(section, "alpha_cutoff", material.alphaCutoff);
    if (!(material.alphaCutoff >= 0.0f && material.alphaCutoff <= 1.0f)) // (written so that NaN fails too)
    {
        error = "[" + section + "] alpha_cutoff: 0 .. 1";
        return false;
    }
    material.doubleSided = config.GetBool(section, "double_sided", false);
    const std::string shading = config.GetString(section, "shading", "town");
    if (!ParseShading(shading, material.shading))
    {
        error = "[" + section + "] shading: town, character or face, not '" + shading + "'";
        return false;
    }
    out = material;
    return true;
}

} // namespace dl
