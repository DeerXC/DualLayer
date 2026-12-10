// Gpu.h - everything that lives on the GPU, made and lost together: the device, the models and the overlay.
// Owns:      the device (a new one is made after a loss: a Device that was lost is never reused), Models, Overlay.
// Borrows:   the town, whose polygons are baked into the static batch of each moment at Init.
// Recovery:  a lost device takes all of it, so all of it is made again together (Recover); what lives outside (the
//            town, the body, the camera) is kept.
#pragma once

#include "core/Config.h"
#include "core/Window.h"
#include "render/Device.h"
#include "render/GpuTimer.h"
#include "render/Models.h"
#include "render/Overlay.h"
#include "render/SkinClip.h"
#include "render/SkinModel.h"
#include "scene/Camera.h" // Vec3
#include "scene/Town.h"

#include <memory>

namespace dl
{

/// The looks of the two moments from the lights of the town file (tools/map/dlt.py LIGHT): its colours are sRGB,
/// the renderer works in linear light.
void ApplyTownThemes(Models& models, const town::TownData& town);

struct Gpu
{
    explicit Gpu(const town::TownData& townData) : town(townData)
    {
    }

    std::unique_ptr<Device> device = std::make_unique<Device>();
    Models models;
    Overlay overlay;
    GpuTimer timer;             ///< how long the GPU takes for the parts of a frame (the title bar shows it)
    const town::TownData& town; // BORROWS: the town outlives the GPU objects
    bool materialTest = false;  ///< --material-test (main.cpp): Init places the test models of the materials
    bool skinTest = false;      ///< --skin-test (main.cpp): Init places the skinned test figure
    std::string skinFile;       ///< --skin-file: a cooked character in its place, at rest; empty: the test figure
    SkinModel skinFigure;       ///< the test figure as read (its joints are posed on the CPU every frame)
    int skinFigureIndex = -1;   ///< its number in Models; -1: none
    float skinFigurePlace[4] = {0, 0, 0, 0}; ///< x, y, z (metres) and yaw (radians) beside the start
    std::string playerSkinFile; ///< --player-skin: a cooked character is the traveller; empty: the CPU-built one
    SkinModel playerSkin;       ///< that character as read
    int playerSkinIndex = -1;   ///< its number in Models; -1: the traveller is the CPU-built figure (scene/Avatar.h)
    std::vector<Affine> playerSkinPose; ///< its skinning matrices: the base pose (RelaxedPose) from Init, the clips' each frame
    ClipGait playerGait;        ///< its clips (the .dla beside the .dls, tools/skin/clips.py); not Ready: the base pose
    int playerGripJoint = -1;   ///< the joint the lantern hangs from (the right hand's grip); -1: none
    float playerGrip[3] = {0, 0, 0};    ///< model space: where the lantern's hook hangs from its right hand in that pose

    /// --skin-test: the test figure sways (SwayPose) at `seconds` of the game's clock; a --skin-file character stands
    /// at rest (its own joints have no pose yet). Nothing without the flags.
    void AnimateSkinTest(float seconds);

    /// --player-skin with clips: moves the clips on by `dt` seconds and the `moved` metres of the body on the ground,
    /// poses the traveller in them blended at its ground `speed` (m/s), and moves the grip with its right hand. Call it
    /// before PlayerGrip and PlacePlayerSkin. Nothing without the flag or without clips (the base pose stays).
    /// `paces`: the body's walk, jog and sprint (m/s), each shown as its own clip (ClipGait::SetPaces).
    void AnimatePlayerSkin(float speed, float moved, float dt, const std::vector<float>& paces);
    /// --player-skin: the cooked traveller stands with its feet at `feet`, facing `yaw` (the body's heading: the model
    /// faces its +Z, as yaw 0 does), in both moments; `shown` false hides it (first person). Nothing without the flag.
    void PlacePlayerSkin(const Vec3& feet, float yaw, bool shown);
    /// Where the lantern's hook is in the world for the traveller placed so (PlacePlayerSkin).
    Vec3 PlayerGrip(const Vec3& feet, float yaw) const;

    bool Init(const Window& window, const Config& config, int adapter);
    /// WHY this order: every object must be released before Device::Shutdown reports leaks.
    void Shutdown();
    /// A new device, made from nothing. What the models remember (layer, ripple, wireframe) is kept; the level of
    /// detail goes back to [models] segments.
    bool Recover(const Window& window, const Config& config, int adapter);
};

} // namespace dl
