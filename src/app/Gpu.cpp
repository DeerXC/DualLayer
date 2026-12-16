#include "app/Gpu.h"

#include "core/Log.h"
#include "render/CharacterProps.h"
#include "render/Image.h"
#include "render/Material.h"
#include "render/SkinModel.h"
#include "render/StaticBatch.h"
#include "scene/Lamps.h"

#include <cmath>
#include <string>

namespace dl
{

void ApplyTownThemes(Models& models, const town::TownData& town)
{
    const auto lin = [](const float c[3])
    {
        return DirectX::XMFLOAT3(batch_detail::SrgbToLinear(c[0]), batch_detail::SrgbToLinear(c[1]),
                                 batch_detail::SrgbToLinear(c[2]));
    };
    Models::Theme themes[2];
    for (int i = 0; i < 2; ++i)
    {
        const town::Light& l = town.lights[i];
        Models::Theme& t = themes[i];
        t.toLight = DirectX::XMFLOAT3(l.toLight[0], l.toLight[1], l.toLight[2]);
        t.lightColor = lin(l.color);
        t.clear = lin(l.horizon);
        t.fogDensity = l.fog;
        t.zenith = lin(l.skyTop); // (the town's shade is lit by its sky: render/LightingSettings.h SkyLightOf)
        t.groundFill = lin(l.bounce);
        t.mistBase = town.sea; // the mist lies [lighting] mist_from over it
        t.mistDensity = l.mist;
        t.tint = DirectX::XMFLOAT3(1.0f, 1.0f, 1.0f); // the town has its own colours: no stone tint
        t.weathering = 0.0f;
    }
    models.SetThemes(themes[0], themes[1]);
}

namespace
{

constexpr char kMaterialTestFile[] = "data/test/materials.ini";

/// --material-test: a checker cube and a cut-out leaf about three metres in front of the start, in both moments, drawn
/// with the materials of data/test/materials.ini (textures from tools/test_textures.py). Nothing of the town changes:
/// without the flag no model is drawn with a material.
void AddMaterialTest(Models& models, const town::TownData& town)
{
    Config file;
    const Config::ParseResult read = file.LoadFile(kMaterialTestFile);
    for (const std::string& error : read.errors)
    {
        DL_LOG_ERROR("Gpu", "%s: %s", kMaterialTestFile, error.c_str());
    }
    Material checker;
    Material leaf;
    std::string error;
    if (!ReadMaterial(file, "checker", checker, error) || !ReadMaterial(file, "leaf", leaf, error))
    {
        DL_LOG_ERROR("Gpu", "%s: %s; no material test", kMaterialTestFile, error.c_str());
        return;
    }
    const float forward[2] = {std::sin(town.spawnYaw), std::cos(town.spawnYaw)}; // x, z (docs/CONVENTIONS.md)
    const float right[2] = {forward[1], -forward[0]};
    MaterialModel cube;
    cube.shape = TexturedShape::Cube;
    cube.material = models.AddMaterial(checker);
    // left of the line of sight (the body of the traveller stands on it and would hide the cube)
    cube.position[0] = town.spawn.x + 3.0f * forward[0] - 1.0f * right[0];
    cube.position[1] = town.spawn.y + 0.5f; // standing on the ground of the start
    cube.position[2] = town.spawn.z + 3.0f * forward[1] - 1.0f * right[1];
    cube.yaw = town.spawnYaw;
    MaterialModel quad;
    quad.shape = TexturedShape::Quad;
    quad.material = models.AddMaterial(leaf);
    quad.position[0] = cube.position[0] + 2.2f * right[0];
    quad.position[1] = town.spawn.y + 0.9f;
    quad.position[2] = cube.position[2] + 2.2f * right[1];
    quad.scale[0] = quad.scale[1] = 1.2f;
    quad.yaw = town.spawnYaw + 0.6f; // turned a little: walking round it shows its back, lit as its front
    models.SetMaterialModels({cube, quad});
    DL_LOG_INFO("Gpu", "material test: a checker cube at %.1f %.1f %.1f and a leaf beside it", cube.position[0],
                cube.position[1], cube.position[2]);
}

constexpr char kSkinTestFile[] = "data/test/figure.dls"; // committed: the traveller when the cooked one is missing
constexpr char kPlayerSkinFile[] = "build/skin/player.dls"; // [player] skin when the config has none
constexpr float kSwayRadians = 0.35f; // how far each joint of the test figure sways

/// A model's place in the world as Models draws it (render/ModelsSkinned.cpp): turned by `yaw` round Y, then moved to
/// `feet` (x, y, z), for the springs, which swing in the world.
Affine PlacedAt(const float feet[3], float yaw)
{
    const float up[3] = {0.0f, 1.0f, 0.0f};
    Affine placed = RotationAxis(up, yaw);
    placed.m[3][0] = feet[0];
    placed.m[3][1] = feet[1];
    placed.m[3][2] = feet[2];
    return placed;
}
// the traveller's base pose (without clips): the upper arms 70 degrees down from the T-pose, so the
// hands hang beside the thighs clear of the clothes, and the elbows a little bent, as a body at ease holds them
constexpr float kArmDownRadians = 70.0f * 3.14159265f / 180.0f;
constexpr float kElbowBendRadians = 12.0f * 3.14159265f / 180.0f;

} // namespace

void Gpu::AnimateSkinTest(float seconds, const Vec3* lookAt)
{
    if (skinFigureIndex < 0)
    {
        return;
    }
    // the sway turns every joint, which suits the six of the test figure; a real character (hair and skirt joints
    // too) stands at rest until it has poses of its own
    const float sway = skinFile.empty() ? kSwayRadians : 0.0f;
    const float dt = seconds - skinFigureClock;
    skinFigureClock = seconds;
    std::vector<Affine> turns = SwayPose(skinFigure, seconds, sway);
    const Affine placed = PlacedAt(skinFigurePlace, skinFigurePlace[3]);
    skinFigureSprings.Update(skinFigure, turns, placed, dt);
    const float target[3] = {lookAt ? lookAt->x : 0.0f, lookAt ? lookAt->y : 0.0f, lookAt ? lookAt->z : 0.0f};
    skinFigureGaze.Apply(skinFigure, turns, placed, lookAt ? target : nullptr);
    const std::vector<Affine> skin = SkinMatrices(skinFigure, turns);
    models.SetSkinnedPose(skinFigureIndex,
                          DirectX::XMFLOAT3(skinFigurePlace[0], skinFigurePlace[1], skinFigurePlace[2]),
                          skinFigurePlace[3], 3u, skin);
    ShowFace(skinFigureIndex, skinFigure, skinFigureFace, dt);
}

void Gpu::ShowFace(int index, const SkinModel& model, CharacterFace& face, float dt)
{
    // the sum is made again only when the weights changed: still most of the time, every frame of a blink or a fade
    if (index >= 0 && face.Advance(dt))
    {
        SumMoves(model, face.Weights(), faceMoves);
        models.SetSkinnedMoves(index, faceMoves);
    }
}

void Gpu::AnimatePlayerSkin(const PlayerMotion& m)
{
    ShowFace(playerSkinIndex, playerSkin, playerFace, m.dt); // the face blinks with clips and without
    if (playerSkinIndex < 0 || !playerGait.Ready())
    {
        return;
    }
    playerGait.SetPaces(m.paces); // every frame: a pace changed in the config (F5) is followed at once
    playerGait.Advance(m.speed, m.moved, m.dt);
    // the base layer: the state's pose, cross-faded from what was shown (DESIGN 6.7, Motion in layers)
    MotionInput in;
    in.grounded = m.grounded;
    in.jumping = m.jumping;
    in.clambering = m.clambering;
    in.landWeight = m.landWeight;
    in.dt = m.dt;
    playerStates.Update(in);
    ClipPose target;
    switch (playerStates.State())
    {
    case MotionState::Air:
        target = AirPose(playerGait, playerSkin, playerStates.AirSeconds(), m.verticalSpeed);
        break;
    case MotionState::Clamber:
        target = ClamberPose(playerSkin);
        break;
    default: // the ground and a landing (whose dip is put on the hips by the foot IK)
        target = playerGait.GroundPose(playerSkin, m.speed);
        break;
    }
    const ClipPose pose = playerStates.Blend(target);
    std::vector<Affine> turns = PoseTurns(playerSkin, pose, playerGait.Hips());
    // the first layer over it: the feet on the floor under them
    const float feet[3] = {m.feet.x, m.feet.y, m.feet.z};
    playerFeet.Apply(playerSkin, turns, pose.rise, playerStates.Dip(m.landWeight), playerStates.IkWeight(), m.speed,
                     feet, m.yaw, m.floor, m.dt);
    // the last layer: the springs swing after the body and the feet, in the world where it stands
    playerSprings.Update(playerSkin, turns, PlacedAt(feet, m.yaw), m.dt);
    playerSkinPose = SkinMatrices(playerSkin, turns);
    JointPlace(playerSkin, playerSkinPose, playerGripJoint, playerGrip); // false (no hand): the grip stays where it was
}

void Gpu::PlacePlayerSkin(const Vec3& feet, float yaw, bool shown)
{
    // the contact shadow on the ground under the feet (DESIGN 6.7): only while a figure is drawn
    models.SetContactShadow(DirectX::XMFLOAT3(feet.x, feet.y, feet.z), shown && playerSkinIndex >= 0);
    if (playerSkinIndex < 0)
    {
        return;
    }
    // the pose was set by AnimatePlayerSkin (or is the base pose); here only the world matrix: the body's place and
    // heading
    models.SetSkinnedPose(playerSkinIndex, DirectX::XMFLOAT3(feet.x, feet.y, feet.z), yaw, shown ? 3u : 0u,
                          playerSkinPose);
}

Vec3 Gpu::PlayerGrip(const Vec3& feet, float yaw) const
{
    // the grip in model space turned by the yaw round Y (XMMatrixRotationY: +Z goes to (sin, 0, cos)), then moved
    const float s = std::sin(yaw);
    const float c = std::cos(yaw);
    return {feet.x + c * playerGrip[0] + s * playerGrip[2], feet.y + playerGrip[1],
            feet.z - s * playerGrip[0] + c * playerGrip[2]};
}

bool Gpu::Init(const Window& window, const Config& config, int adapter)
{
    if (!device->Init(window.Handle(), window.Width(), window.Height(), adapter,
                      config.GetBool("render", "vsync", true)) ||
        !models.Init(device->GetDevice(), config.GetInt("models", "segments", 32)) ||
        !overlay.Init(device->GetDevice()))
    {
        return false;
    }
    timer.Init(device->GetDevice()); // a device without timestamp queries is not an error: the title bar says gpu n/a
    models.SetTimer(&timer);
    models.LoadRipple(config);   // the ripple between the moments: [ripple] in the config
    models.LoadLighting(config); // the shadows, the lamps, the exposure: [lighting] in the config
    models.SetStaticLamps(
        town::TownLamps(town)); // the street lamps of the town: the renderer chooses the nearest ones every frame
    // the town (scene/Town.h): its own looks, its polygons baked into the static batch of each layer, its still water
    // into the water pass
    ApplyTownThemes(models, town);
    models.SetSeaLevel(town.sea); // the drops of the rain end in it, and it has rings of its own
    // one moment at a time, so that only one baked batch is in memory at once; sorted into squares of the ground, so
    // that a view draws only the squares it can see ([render] batch_cell). Baked here again after a lost device:
    // Models keeps no copy.
    const float cell = config.GetFloat("render", "batch_cell", 16.0f);
    for (int layer = 0; layer < 2; ++layer)
    {
        if (!models.SetStaticTown(layer, town.BakeLayer(layer), cell) ||
            !models.SetStaticWater(layer, town.BakeWater(layer)))
        {
            DL_LOG_ERROR("Gpu", "the static batch of moment %d could not be made", layer);
            return false;
        }
    }
    // the occlusion map of its hand-made meshes (docs/ARCHITECTURE.md, Hand-made art): without it they are drawn, unshaded by it, and the log
    // says why
    Image artMap;
    std::string error;
    if (town.NeedsArtMap() && !ReadImage(town::kArtMap, artMap, error))
    {
        DL_LOG_ERROR("Gpu", "%s: the hand-made town is drawn without its occlusion", error.c_str());
    }
    models.SetArtMap(artMap);
    models.SetGround(town.ground); // the colours of the ground (docs/DESIGN.md 7.13)
    if (materialTest)
    {
        AddMaterialTest(models, town);
    }
    // --skin-test: the figure on the planks of the pier, 2.2 m ahead of the start and 1.1 m right, facing it, in both
    // moments, so that its shadow falls on the deck (4 m ahead and 2.4 m left it stood in the water off the pier's end);
    // read again after a lost device, as the materials are
    skinFigureIndex = -1;
    if (skinTest)
    {
        std::string skinError;
        const std::string file = skinFile.empty() ? std::string(kSkinTestFile) : skinFile;
        if (!ReadSkinModel(file, skinFigure, skinError))
        {
            DL_LOG_ERROR("Gpu", "%s; no skin test", skinError.c_str());
        }
        else
        {
            if (!skinProp.empty())
            {
                // --skin-prop: a box 12 cm a side, of wood, hanging 10 cm under the joint as the figure stands at rest
                const float size[3] = {0.12f, 0.12f, 0.12f};
                const float wood[3] = {0.30f, 0.16f, 0.07f};
                Affine under;
                under.m[3][1] = -0.10f;
                if (!AttachProp(skinFigure, skinProp.c_str(), PropBox(size, wood), under, skinError))
                {
                    DL_LOG_WARN("Gpu", "--skin-prop: %s", skinError.c_str());
                }
            }
            skinFigureIndex = models.AddSkinnedModel(skinFigure, "Models.Skinned.TestFigure");
            const float forward[2] = {std::sin(town.spawnYaw), std::cos(town.spawnYaw)}; // x, z
            const float right[2] = {forward[1], -forward[0]};
            skinFigurePlace[0] = town.spawn.x + 2.2f * forward[0] + 1.1f * right[0];
            skinFigurePlace[1] = town.spawn.y;
            skinFigurePlace[2] = town.spawn.z + 2.2f * forward[1] + 1.1f * right[1];
            skinFigurePlace[3] = town.spawnYaw + 3.14159265f; // the figure faces its +Z: turned round, it faces the start
            // its face: a seed of its own, so it does not blink with the traveller; --skin-face shows one by name
            skinFigureFace = CharacterFace(skinFigure, 2u);
            if (!skinFace.empty() && !skinFigureFace.SetFace(skinFace))
            {
                DL_LOG_WARN("Gpu", "--skin-face %s: the figure has no expression of that name", skinFace.c_str());
            }
            skinFigureClock = 0.0f;
            skinFigureSprings.Reset();
            skinFigureGaze = CharacterGaze(skinFigure);
            AnimateSkinTest(0.0f);
            DL_LOG_INFO("Gpu", "skin test: %zu joints, %zu vertices at %.1f %.1f %.1f", skinFigure.joints.size(),
                        skinFigure.vertices.size(), skinFigurePlace[0], skinFigurePlace[1], skinFigurePlace[2]);
        }
    }
    // the traveller: the cooked character of --player-skin, else [player] skin, in its base pose until its clips move
    // it; read again after a lost device. The model and its Mixamo clips are never committed, so a fresh clone has
    // neither: then the committed test figure stands in, and the log says how to cook the real one
    playerSkinIndex = -1;
    const std::string wanted =
        !playerSkinFile.empty() ? playerSkinFile : config.GetString("player", "skin", kPlayerSkinFile);
    std::string skinError;
    std::string travellerFile = wanted;
    bool skinRead = ReadSkinModel(travellerFile, playerSkin, skinError);
    if (!skinRead)
    {
        DL_LOG_WARN("Gpu", "%s; the test figure stands in. To cook the traveller: python tools/skin/cook.py player.vrm "
                           "%s, then its clips (docs/ARCHITECTURE.md, Skinned characters)",
                    skinError.c_str(), wanted.c_str());
        travellerFile = kSkinTestFile;
        skinRead = ReadSkinModel(travellerFile, playerSkin, skinError);
        if (!skinRead)
        {
            DL_LOG_ERROR("Gpu", "%s; no traveller is drawn", skinError.c_str());
        }
    }
    if (skinRead)
    {
        playerSkinIndex = models.AddSkinnedModel(playerSkin, "Models.Skinned.Traveller");
        playerFace = CharacterFace(playerSkin, 1u);
        playerSprings.Reset();
        playerSkinPose = SkinMatrices(playerSkin, RelaxedPose(playerSkin, kArmDownRadians, kElbowBendRadians));
        // the hook hangs where the fingers close: the knuckle of the middle finger, else the wrist
        playerGripJoint = FindJoint(playerSkin, "rightMiddleProximal");
        playerGripJoint = playerGripJoint >= 0 ? playerGripJoint : FindJoint(playerSkin, "rightHand");
        if (!JointPlace(playerSkin, playerSkinPose, playerGripJoint, playerGrip))
        {
            playerGrip[0] = 0.25f; // no right hand: beside the right hip
            playerGrip[1] = 0.8f;
            playerGrip[2] = 0.0f;
        }
        DL_LOG_INFO("Gpu", "traveller: %s, %zu joints, %zu vertices, the grip at %.2f %.2f %.2f",
                    travellerFile.c_str(), playerSkin.joints.size(), playerSkin.vertices.size(), playerGrip[0],
                    playerGrip[1], playerGrip[2]);
        // its clips: the file of the same name beside it with .dla (tools/skin/clips.py); without them it stands
        // in the base pose, and the log says why
        const std::size_t dot = travellerFile.find_last_of('.');
        const std::string clipFile = travellerFile.substr(0, dot) + ".dla";
        std::vector<SkinClip> clips;
        std::string clipError;
        playerGait = ClipGait{};
        if (ReadSkinClips(clipFile, playerSkin, clips, clipError) && playerGait.Set(playerSkin, clips, clipError))
        {
            const std::vector<float>& own = playerGait.GaitSpeeds();
            DL_LOG_INFO("Gpu", "traveller clips: %s, walk %.2f m/s, run %.2f m/s, sprint %s; air: %s", clipFile.c_str(),
                        own[0], own[1], own.size() > 2 ? std::to_string(own[2]).substr(0, 4).c_str() : "none",
                        playerGait.Jump() != nullptr && playerGait.Fall() != nullptr ? "jump and fall clips"
                        : playerGait.Jump() != nullptr || playerGait.Fall() != nullptr ? "one clip, one pose in code"
                                                                                       : "poses in code");
            // the states and the foot IK: [motion] in the config
            MotionSettings motion;
            motion.fadeSeconds = config.GetFloat("motion", "fade_seconds", motion.fadeSeconds);
            motion.landFadeSeconds = config.GetFloat("motion", "land_fade_seconds", motion.landFadeSeconds);
            motion.airDelay = config.GetFloat("motion", "air_delay", motion.airDelay);
            motion.landingDip = config.GetFloat("motion", "landing_dip", motion.landingDip);
            playerStates = ClipStates{};
            playerStates.SetSettings(motion);
            FootIkSettings ik;
            ik.reachUp = config.GetFloat("motion", "ik_reach_up", ik.reachUp);
            ik.reachDown = config.GetFloat("motion", "ik_reach_down", ik.reachDown);
            ik.hipsDropMax = config.GetFloat("motion", "ik_hips_drop_max", ik.hipsDropMax);
            ik.swingSpeed = config.GetFloat("motion", "ik_swing_speed", ik.swingSpeed);
            if (!playerFeet.Set(playerSkin, ik))
            {
                DL_LOG_INFO("Gpu", "traveller: no humanoid legs, no foot IK");
            }
        }
        else
        {
            DL_LOG_INFO("Gpu", "traveller clips: %s; it stands in the base pose", clipError.c_str());
        }
    }
    return true;
}

void Gpu::Shutdown()
{
    overlay.Shutdown();
    models.Shutdown();
    timer.Shutdown();
    device->Shutdown();
}

bool Gpu::Recover(const Window& window, const Config& config, int adapter)
{
    Shutdown();
    device = std::make_unique<Device>(); // a new object: a Device that was lost is never reused
    return Init(window, config, adapter);
}

} // namespace dl
