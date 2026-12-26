#include "app/Gpu.h"

#include "core/Log.h"
#include "render/CharacterProps.h"
#include "render/Image.h"
#include "render/Material.h"
#include "render/QualitySettings.h"
#include "render/ShaderCompiler.h"
#include "render/SmaaSettings.h"
#include "render/SkinModel.h"
#include "render/StaticBatch.h"
#include "scene/Day.h"
#include "scene/Lamps.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <string>

namespace dl
{

namespace
{

constexpr char kMaterialTestFile[] = "data/test/materials.ini";

/// --material-test: a checker cube and a cut-out leaf about three metres in front of the start, in every prop state, drawn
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
constexpr float kRhythmRate = 2.0f;    // 1 / seconds: how fast the gait finds the rhythm of the treads (render/StepPlan.h Early)
constexpr float kArmDownRadians = 70.0f * 3.14159265f / 180.0f;
constexpr float kElbowBendRadians = 12.0f * 3.14159265f / 180.0f;

constexpr int kSkirtLogFrames = 600;  // the log tells the skirt's cost once in so many frames

constexpr float kRadiansPerDegree = 0.017453293f;
// WHY a second one: these digits are another float in the last places, and the same bits keep the hair's motion as it was tuned
constexpr float kHairRadiansPerDegree = 0.01745329f;

/// A point of the world in the space of a model placed as PlacedAt does: the inverse of its turn and its move.
void ToModel(const float world[3], const Vec3& feet, float yaw, float out[3])
{
    const float sy = std::sin(yaw);
    const float cy = std::cos(yaw);
    const float dx = world[0] - feet.x;
    const float dz = world[2] - feet.z;
    out[0] = cy * dx - sy * dz;
    out[1] = world[1] - feet.y;
    out[2] = sy * dx + cy * dz;
}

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
                          skinFigurePlace[3], scene::kAllStates, skin);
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
    playerFace.SetFace(m.face, m.faceWeight);
    ShowFace(playerSkinIndex, playerSkin, playerFace, m.dt); // the face blinks with clips and without
    if (playerSkinIndex < 0 || !playerGait.Ready())
    {
        return;
    }
    playerGait.SetPaces(m.paces); // every frame: a pace changed in the config (F5) is followed at once
    playerGait.SetStair(m.stair, m.going);
    playerGait.Advance(m.speed, m.moved, m.dt);
    // the base layer: the state's pose, cross-faded from what was shown (docs/ARCHITECTURE.md, Skinned characters)
    MotionInput in;
    in.grounded = m.grounded;
    in.landWeight = m.landWeight;
    in.dt = m.dt;
    in.speed = m.bodySpeed;
    in.moved = m.moved;
    in.wishSpeed = m.wishSpeed;
    in.brakeLeft = m.brakeLeft;
    in.turningBack = m.turningBack;
    in.yaw = m.yaw;
    in.cycle = playerGait.Cycle();
    in.turn = m.turn;
    in.stair = m.stair;
    in.shift = playerIdle.Shifts();
    in.act = m.deed != Deed::None ? static_cast<int>(m.deed) : static_cast<int>(playerIdle.ActNow());
    in.drive = m.drive;
    in.stance = playerGait.Stance();
    if (playerStates.Update(in))
    {
        float phase = 0.0f;
        float metres = 0.0f;
        if (playerStates.TakePhase(phase, metres)) // the move left hands its foot to the gait
        {
            playerGait.SetCycle(phase, metres, m.speed);
        }
        if (playerStates.Node().clock == MotionClock::Gait)
        {
            playerGait.RestartIdle();
        }
    }
    if (playerStates.Node().stance >= 0) // every frame: the gait goes on under a stop and takes the leg of its own phase
    {
        playerGait.SetStance(playerStates.Node().stance);
    }
    const std::size_t joints = playerSkin.joints.size();
    ClipPose target;
    if (playerStates.Clip() == nullptr) // the ground and a landing (whose dip is put on the hips by the foot IK)
    {
        target = playerGait.GroundPose(playerSkin, m.speed);
    }
    else if (playerStates.Node().clock == MotionClock::Loop || playerStates.Node().clock == MotionClock::Drive)
    {
        const SkinClip& loop = *playerStates.Clip();
        target = SampleClip(loop, playerStates.MoveFrame() / static_cast<float>(loop.frames), joints);
        if (playerStates.Node().clock == MotionClock::Loop) // the fall: the body's own way down carries the height
        {
            target.rise = 0.0f;
        }
    }
    else // a move: its clip at the frame its clock found, turned as far as the clip has turned
    {
        target = SampleClipAt(*playerStates.Clip(), playerStates.MoveFrame(), joints);
        TurnFigure(playerSkin, target, playerGait.Hips(), playerStates.ExtraYaw());
    }
    ClipPose pose = playerStates.Blend(target);
    // over it: the back leans into a turn and with a change of speed and folds over a landing, on the ground only (the IK's weight)
    // (by the heading shown: in a turn the clip's, not the drawn one that turns at once toward the keys)
    playerLean.Update(m.speed, m.yaw + playerStates.ExtraYaw(), m.dt, playerStates.Node().lean ? playerStates.IkWeight() : 0.0f,
                      playerStates.Dip(m.landWeight), m.turn);
    playerLean.Apply(playerSkin, pose);
    playerHold.Apply(pose, m.holds, m.line, m.dt);
    playerArms.Apply(playerSkin, pose, m.dt);
    const float standing[3] = {m.feet.x, m.feet.y, m.feet.z};
    playerSway.Apply(playerSkin, pose, playerGait.Hips(), PlacedAt(standing, m.yaw), m.dt, m.holds != Holds::Keg);
    // then what the figure attends to: a still body changes legs, has its small acts and glances at the camera; the head
    // turns toward the thing in reach, else toward the glance, and the eyes finish the look
    const bool still = m.grounded && m.wishSpeed <= 0.0f && m.bodySpeed < 0.05f;
    playerIdle.Update(still, m.lookSet || m.holds != Holds::None, m.dt); // full hands do not go to the strap or the camera
    float lookWorld[3] = {0.0f, 0.0f, 0.0f};
    const bool looking = LookPoint(m, lookWorld);
    float lookModel[3] = {0.0f, 0.0f, 0.0f};
    ToModel(lookWorld, m.feet, m.yaw, lookModel);
    playerLook.Update(looking ? lookModel : nullptr, pose.rise, m.dt);
    playerLook.Apply(playerSkin, pose);
    std::vector<Affine> turns = PoseTurns(playerSkin, pose, playerGait.Hips());
    playerSteps.Update(playerSkin, turns, m.grounded, m.dt);
    // the first layer over it: the feet on the floor under them
    const float feet[3] = {m.feet.x, m.feet.y, m.feet.z};
    StepPlanInput plan;
    std::copy(feet, feet + 3, plan.feet);
    plan.yaw = m.yaw;
    std::copy(m.way, m.way + 2, plan.way);
    plan.cycle = playerGait.Cycle();
    plan.stride = playerGait.StrideNow(m.speed);
    const bool walks = playerStates.Node().clock == MotionClock::Gait && !still && m.grounded;
    plan.stair = walks && std::fabs(m.stair) > 0.0f && m.speed > 0.3f;
    playerPlan.Update(plan, m.floor, m.ramp);
    // the rhythm finds the treads: the cycle is held back while the landings lie ahead of the stride, hurried while behind
    playerGait.HoldBack(playerPlan.Early() * (1.0f - std::exp(-kRhythmRate * m.dt)) * std::fabs(m.stair), m.moved, m.speed);
    playerFeet.Apply(playerSkin, turns, pose.rise, playerStates.Dip(m.landWeight), playerStates.IkWeight(), m.speed,
                     feet, m.yaw, m.grounded ? m.floor : FloorProbe{}, m.dt,
                     walks ? plan.stride.grade : 0.0f, &playerPlan); // off an edge the ground below pulled the hips down
    playerGaze.Apply(playerSkin, turns, PlacedAt(feet, m.yaw), looking ? lookWorld : nullptr);
    // the last layer: the springs swing after the body and the feet, in the world where it stands
    playerSprings.Update(playerSkin, turns, PlacedAt(feet, m.yaw), m.dt, playerStates.ExtraYaw());
    playerReach.Apply(playerSkin, turns, m.reach); // from where the springs have the camera
    playerSkinPose = SkinMatrices(playerSkin, turns);
    // and the skirt over the legs as posed (DESIGN 6.7)
    if (playerSkirtMesh.vertexCount > 0)
    {
        SwingSkirt(m, turns);
    }
}

bool Gpu::LookPoint(const PlayerMotion& m, float out[3]) const
{
    if (m.lookSet)
    {
        out[0] = m.lookAt.x, out[1] = m.lookAt.y, out[2] = m.lookAt.z;
        return true;
    }
    if (playerIdle.Glances())
    {
        out[0] = m.camera.x, out[1] = m.camera.y, out[2] = m.camera.z;
        return true;
    }
    return false;
}

void Gpu::SwingSkirt(const PlayerMotion& m, std::vector<Affine>& turns)
{
    const auto start = std::chrono::steady_clock::now();
    const float feet[3] = {m.feet.x, m.feet.y, m.feet.z};
    playerSkirt.Update(playerSkirtMesh, playerSkin, playerSkinPose, PlacedAt(feet, m.yaw), m.dt, models.SkirtLook());
    if (playerHands.Apply(playerSkirtMesh, playerSkirt.Cage(), playerSkin, turns, m.dt)) // the skirt hangs by the legs alone
    {
        playerSkinPose = SkinMatrices(playerSkin, turns);
    }
    playerSkirtMs += std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
    if (++playerSkirtFrames == kSkirtLogFrames)
    {
        DL_LOG_INFO("Gpu", "skirt: %.4f ms a frame on the CPU", playerSkirtMs / playerSkirtFrames);
        playerSkirtMs = 0.0;
        playerSkirtFrames = 0;
    }
    models.SetSkinnedCloth(playerSkinIndex, playerSkirtMesh.firstVertex, playerSkirtMesh.vertexCount,
                           playerSkirt.Drawn());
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
    models.SetSkinnedPose(playerSkinIndex, DirectX::XMFLOAT3(feet.x, feet.y, feet.z), yaw,
                          shown ? scene::kAllStates : 0u, playerSkinPose);
}

void Gpu::WearCamera(bool worn)
{
    models.HideSkinnedPart(playerSkinIndex, worn ? -1 : playerCameraPart);
}

void Gpu::TracePlayer(std::FILE* out, int frame, const Vec3& feet, float yaw, float speed) const
{
    static constexpr const char* kTraced[] = {
        "hips",         "spine",         "chest",         "upperChest",    "neck",          "head",          "leftShoulder",
        "leftUpperArm", "leftLowerArm",  "leftHand",      "leftMiddleProximal", "leftUpperLeg",  "leftLowerLeg",  "leftFoot",
        "leftToes",     "rightShoulder", "rightUpperArm", "rightLowerArm", "rightHand",     "rightMiddleProximal", "rightUpperLeg",
        "rightLowerLeg", "rightFoot",    "rightToes",     "camera"};
    if (playerSkinIndex < 0 || !playerGait.Ready())
    {
        return;
    }
    if (std::ftell(out) == 0)
    {
        std::fputs("frame\tfeet.x\tfeet.y\tfeet.z\tyaw\tspeed\tnode\tcycle", out);
        for (const char* name : kTraced)
        {
            std::fprintf(out, "\t%s.x\t%s.y\t%s.z", name, name, name);
        }
        std::fputs("\tgaze.x\tgaze.y\tgaze.z\tstep\n", out);
    }
    const float at[3] = {feet.x, feet.y, feet.z};
    const Affine placed = PlacedAt(at, yaw);
    std::fprintf(out, "%d\t%.5f\t%.5f\t%.5f\t%.5f\t%.4f\t%s\t%.5f", frame, feet.x, feet.y, feet.z, yaw, speed,
                 playerStates.Node().name.c_str(), playerGait.Cycle());
    const auto write = [out](const float p[3]) { std::fprintf(out, "\t%.5f\t%.5f\t%.5f", p[0], p[1], p[2]); };
    for (const char* name : kTraced)
    {
        float inModel[3] = {};
        float inWorld[3] = {};
        JointPlace(playerSkin, playerSkinPose, FindJoint(playerSkin, name), inModel);
        TransformPoint(placed, inModel, inWorld);
        write(inWorld);
    }
    // where the head faces: a direction, not a place (the model faces +z at rest)
    const int head = FindJoint(playerSkin, "head");
    const Affine& h = playerSkinPose[static_cast<std::size_t>(std::max(head, 0))];
    float ahead[3] = {};
    for (int k = 0; k < 3; ++k)
    {
        ahead[k] = h.m[2][0] * placed.m[0][k] + h.m[2][1] * placed.m[1][k] + h.m[2][2] * placed.m[2][k];
    }
    write(ahead);
    std::fprintf(out, "\t%d\n", (playerSteps.Fell(0) ? 1 : 0) + (playerSteps.Fell(1) ? 2 : 0)); // 1 the left foot came down, 2 the right
}

bool Gpu::PlayerHand(const Vec3& feet, float yaw, bool right, Vec3& out) const
{
    float inModel[3] = {};
    if (playerSkinIndex < 0 || !JointPlace(playerSkin, playerSkinPose, FindJoint(playerSkin, right ? "rightHand" : "leftHand"), inModel))
    {
        return false;
    }
    // the joint is the wrist: the fist closes farther on, along the forearm
    float elbow[3] = {};
    if (JointPlace(playerSkin, playerSkinPose, FindJoint(playerSkin, right ? "rightLowerArm" : "leftLowerArm"), elbow))
    {
        constexpr float kToFist = 0.07f; // UNITS: metres
        const float along[3] = {inModel[0] - elbow[0], inModel[1] - elbow[1], inModel[2] - elbow[2]};
        const float length = std::sqrt(along[0] * along[0] + along[1] * along[1] + along[2] * along[2]);
        for (int k = 0; k < 3 && length > 1.0e-4f; ++k)
        {
            inModel[k] += along[k] / length * kToFist;
        }
    }
    const float at[3] = {feet.x, feet.y, feet.z};
    float inWorld[3] = {};
    TransformPoint(PlacedAt(at, yaw), inModel, inWorld);
    out = {inWorld[0], inWorld[1], inWorld[2]};
    return true;
}

bool Gpu::PlayerGrip(const Vec3& feet, float yaw, Vec3& out) const
{
    // WHY this joint: of the clips take_lamp, hold_lamp and hang it is nearest to the ring they were made for (data/motion/player.toml)
    float inModel[3] = {};
    if (playerSkinIndex < 0 || !JointPlace(playerSkin, playerSkinPose, FindJoint(playerSkin, "rightMiddleIntermediate"), inModel))
    {
        return false;
    }
    const float at[3] = {feet.x, feet.y, feet.z};
    float inWorld[3] = {};
    TransformPoint(PlacedAt(at, yaw), inModel, inWorld);
    constexpr float kInTheFist = 0.015f; // UNITS: metres: over the joint, so the curled fingers are round the bar of the ring; at the joint a gap was seen under them
    out = {inWorld[0], inWorld[1] + kInTheFist, inWorld[2]};
    return true;
}

bool Gpu::Init(const Window& window, const Config& config, int adapter)
{
    if (!InitDevice(window, config, adapter) || !BakeTown(config))
    {
        return false;
    }
    if (materialTest)
    {
        AddMaterialTest(models, town);
    }
    LoadTestFigure();
    LoadTraveller(config);
    LoadCast();
    return true;
}

bool Gpu::InitDevice(const Window& window, const Config& config, int adapter)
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
    const QualitySettings quality = ReadQuality(config); // [render] quality (DESIGN 11)
    models.SetPictureScale(quality.scale);
    models.SetSamples(quality.samples); // the pictures' samples a pixel (DESIGN 12.1)
    models.SetGrassQuality(quality.grass);
    models.SetWetMirror(quality.wetMirror);
    models.SetDepthOfField(quality.depthOfField);
    if (ReadSmaaOn(config))
    {
        smaa.Init(device->GetDevice(), &timer); // a failure is logged: the picture is drawn without it
    }
    photos.Create(device->GetDevice(), static_cast<int>(day::Photos().size())); // a failure is logged
    finder.Init(device->GetDevice()); // a failure is logged: the camera is then raised without its frame
    LogShaderCache(); // every shader of the game is made by now
    models.LoadRipple(config);   // the ripple between the moments: [ripple] in the config
    models.LoadLighting(config); // the shadows, the lamps, the exposure and the four sets of light of the config
    models.ForceLighting(light);
    return true;
}

bool Gpu::BakeTown(const Config& config)
{
    const std::vector<PointLight> lamps = town::TownLamps(town);
    models.SetStaticLamps(lamps); // the street lamps of the town: the renderer chooses the nearest ones every frame
    // the lit cloth of the stage, mirrored by the water as one broad light (docs/DESIGN.md 8.9)
    const auto place = [this](const char* name)
    {
        const auto at = std::find_if(town.places.begin(), town.places.end(), [name](const town::Place& p) { return p.name == name; });
        return at != town.places.end() ? DirectX::XMFLOAT3{at->at.x, at->at.y, at->at.z} : DirectX::XMFLOAT3{};
    };
    models.SetSailPlace(place("the lit sail"), place("the lit sail's side"), place("the lit sail's top"));
    // a batch of the town with the moment each of its lights goes out in it (docs/DESIGN.md 5.1, beat 4)
    const auto bake = [this, &lamps](int state)
    {
        BatchMesh mesh = town.Bake(state);
        town::TimeLights(mesh, lamps);
        return mesh;
    };
    // the town (scene/Town.h): its polygons baked into the base batch that every picture draws and a batch of the props
    // of each prop state (docs/DESIGN.md 12.1)
    models.SetSeaLevel(town.sea); // the drops of the rain end in it, and it has rings of its own
    // sorted into squares of the ground, so that a view draws only the squares it can see ([render] batch_cell). Baked
    // here again after a lost device: Models keeps no copy.
    const float cell = config.GetFloat("render", "batch_cell", 16.0f);
    bool baked = models.SetStaticTown(bake(town::TownData::kBase), cell);
    for (int state = 0; baked && state < scene::kStateCount; ++state)
    {
        baked = models.SetStateProps(state, bake(state), cell);
    }
    if (!baked)
    {
        DL_LOG_ERROR("Gpu", "the static batch of the town could not be made");
        return false;
    }
    // the occlusion map of its hand-made meshes (docs/ARCHITECTURE.md, Hand-made art): without it they are drawn, unshaded by it, and the log
    // says why
    ArtMap artMap;
    std::string error;
    if (town.NeedsArtMap() && !ReadArtMap(town::kArtMap, artMap, error))
    {
        DL_LOG_ERROR("Gpu", "%s: the hand-made town is drawn without its occlusion", error.c_str());
    }
    models.SetArtMap(artMap);
    // the plants and the picture of their leaves (docs/DESIGN.md 6.13): without it the island is drawn bare, and the log says why
    Image leaves;
    if (!town.plants.empty() && !ReadImage(town::kLeafPicture, leaves, error))
    {
        DL_LOG_ERROR("Gpu", "%s: the island is drawn without its plants", error.c_str());
    }
    else if (!models.SetPlants(town.BakePlants(), leaves, cell))
    {
        DL_LOG_ERROR("Gpu", "the plants could not be made: the island is drawn without them");
    }
    if (!models.SetGrass(town.grass)) // (docs/DESIGN.md 6.13)
    {
        DL_LOG_ERROR("Gpu", "the grass could not be made: the ground is drawn bare");
    }
    models.SetGround(town.ground); // the colours of the ground (docs/DESIGN.md 7.13)
    models.SetShore(town.shore);   // the distance of the sea from the coast, for its glow (docs/DESIGN.md 6.6)
    return true;
}

void Gpu::LoadTestFigure()
{
    // --skin-test: the figure on the planks of the pier, 2.2 m ahead of the start and 1.1 m right, facing it, in every
    // prop state, so that its shadow falls on the deck (4 m ahead and 2.4 m left it stood in the water off the pier's end);
    // read again after a lost device, as the materials are
    skinFigureIndex = -1;
    if (!skinTest)
    {
        return;
    }
    std::string skinError;
    const std::string file = skinFile.empty() ? std::string(kSkinTestFile) : skinFile;
    if (!ReadSkinModel(file, skinFigure, skinError))
    {
        DL_LOG_ERROR("Gpu", "%s; no skin test", skinError.c_str());
        return;
    }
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
    models.PreparePictures({&skinFigure});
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

void Gpu::LoadTraveller(const Config& config)
{
    // the traveller: the cooked character of --player-skin, else [player] skin, in its base pose until its clips move
    // it; read again after a lost device. The model and its clips are never committed, so a fresh clone has
    // neither: then the committed test figure stands in, and the log says how to cook the real one
    playerSkinIndex = -1;
    const std::string wanted =
        !playerSkinFile.empty() ? playerSkinFile : config.GetString("player", "skin", kPlayerSkinFile);
    travellerWanted = wanted;
    std::string skinError;
    std::string travellerFile = wanted;
    if (!ReadSkinModel(travellerFile, playerSkin, skinError))
    {
        // WHY an error when the file is there: it was cooked for another version of the game, and a check that walks through the story with the test
        // figure in her place would pass
        log::Write(std::filesystem::exists(wanted) ? log::Level::Error : log::Level::Warn, "Gpu",
                   "%s; the test figure stands in. To cook the traveller: python tools/skin/cook.py "
                   "player_leg.vrm %s, with --tights build/skin/tights.png when the figure wears tights "
                   "(the mask made first by tools/skin/tights.py), then its clips (docs/BUILD.md)",
                   skinError.c_str(), wanted.c_str());
        travellerFile = kSkinTestFile;
        if (!ReadSkinModel(travellerFile, playerSkin, skinError))
        {
            DL_LOG_ERROR("Gpu", "%s; no traveller is drawn", skinError.c_str());
            return;
        }
    }
    // the skirt over the legs in place of its springs, when the figure has VRoid's skirt springs and a cage
    std::string skirtError;
    playerSkirtMesh = SkirtMesh{};
    playerSkirt.Reset();
    if (BuildSkirt(playerSkin, "Skirt", playerSkirtMesh, skirtError))
    {
        RemoveSprings(playerSkin, "Skirt");
        playerHands.Set(playerSkin);
        DL_LOG_INFO("Gpu", "traveller's skirt: %u columns of %u links over %zu vertices of the body",
                    playerSkirtMesh.columns, playerSkirtMesh.rows - 1 - playerSkirtMesh.band, playerSkirtMesh.body.size());
    }
    else
    {
        DL_LOG_INFO("Gpu", "traveller's skirt stays on springs: %s", skirtError.c_str());
    }
    RemoveSprings(playerSkin, "Bust"); // the body has no swing of its own; what follows it is hair and cloth
    models.PreparePictures({&playerSkin});
    playerSkinIndex = models.AddSkinnedModel(playerSkin, "Models.Skinned.Traveller");
    models.SetSkinnedOutline(playerSkinIndex, playerOutlined);
    playerCameraPart = FindPart(playerSkin, FindJoint(playerSkin, "camera"));
    models.SetSkinnedClothSpan(playerSkinIndex, playerSkirtMesh.rest);
    playerFace = CharacterFace(playerSkin, 1u);
    playerSprings.Reset();
    const auto radians = [&config](const char* key, float degrees) { return std::clamp(config.GetFloat("motion", key, degrees), 1.0f, 180.0f) * kHairRadiansPerDegree; };
    const float root = radians("hair_swing", 16.0f);
    const float tip = radians("hair_swing_tip", 22.0f);
    const float hung = radians("camera_swing", 15.0f);
    const float collar = radians("collar_swing", 14.0f);
    const float scarf = radians("scarf_swing", 17.0f);
    for (SkinSpring& spring : playerSkin.springs)
    {
        for (std::size_t n = 0; n < spring.joints.size(); ++n)
        {
            float& most = spring.joints[n].swingMost;
            most = spring.name == "Hair"     ? (n == 0 ? root : tip)
                   : spring.name == "Camera" ? hung
                   : spring.name == "Collar" ? collar
                   : spring.name == "Scarf"  ? scarf
                                             : most;
        }
    }
    playerSkinPose = SkinMatrices(playerSkin, RelaxedPose(playerSkin, kArmDownRadians, kElbowBendRadians));
    DL_LOG_INFO("Gpu", "traveller: %s, %zu joints, %zu vertices", travellerFile.c_str(), playerSkin.joints.size(),
                playerSkin.vertices.size());
    LoadTravellerMotion(config, travellerFile);
}

void Gpu::LoadTravellerMotion(const Config& config, const std::string& travellerFile)
{
    // its clips: the file of the same name beside it with .dla (tools/skin/keyed.py); without them it stands
    // in the base pose, and the log says why
    const std::size_t dot = travellerFile.find_last_of('.');
    const std::string clipFile = travellerFile.substr(0, dot) + ".dla";
    std::vector<SkinClip> clips;
    std::string clipError;
    playerGait = ClipGait{};
    if (!ReadSkinClips(clipFile, playerSkin, clips, clipError) || !playerGait.Set(playerSkin, clips, clipError))
    {
        DL_LOG_INFO("Gpu", "traveller clips: %s; it stands in the base pose", clipError.c_str());
        return;
    }
    const std::vector<float>& own = playerGait.GaitSpeeds();
    DL_LOG_INFO("Gpu", "traveller clips: %s, walk %.2f m/s, run %.2f m/s, sprint %s", clipFile.c_str(), own[0],
                own[1], own.size() > 2 ? std::to_string(own[2]).substr(0, 4).c_str() : "none");
    // the graph of what is shown when, and the foot IK: [motion] in the config
    MotionSettings motion;
    motion.landingDip = config.GetFloat("motion", "landing_dip", motion.landingDip);
    playerStates = ClipStates{};
    playerStates.SetSettings(motion);
    MotionGraph graph;
    const std::string graphFile = config.GetString("motion", "graph", "data/motion/player.graph");
    if (!graph.Read(graphFile, clipError) || !playerStates.Set(std::move(graph), playerGait, clipError))
    {
        DL_LOG_ERROR("Gpu", "traveller: no motion graph (%s), base pose", clipError.c_str());
        playerGait = ClipGait{};
    }
    FootIkSettings ik;
    ik.reachUp = config.GetFloat("motion", "ik_reach_up", ik.reachUp);
    ik.reachDown = config.GetFloat("motion", "ik_reach_down", ik.reachDown);
    ik.hipsDropMax = config.GetFloat("motion", "ik_hips_drop_max", ik.hipsDropMax);
    ik.swingSpeed = config.GetFloat("motion", "ik_swing_speed", ik.swingSpeed);
    ik.lockRelease = config.GetFloat("motion", "ik_lock_release", ik.lockRelease);
    ik.lockReturnSeconds = config.GetFloat("motion", "ik_lock_return_seconds", ik.lockReturnSeconds);
    ik.lockSpeed = config.GetFloat("motion", "ik_lock_speed", ik.lockSpeed);
    ik.stepSeconds = config.GetFloat("motion", "ik_step_seconds", ik.stepSeconds);
    ik.stepTurn = config.GetFloat("motion", "ik_step_turn", 45.0f) * kRadiansPerDegree;
    if (!playerFeet.Set(playerSkin, ik))
    {
        DL_LOG_INFO("Gpu", "traveller: no humanoid legs, no foot IK");
    }
    playerLook.Set(playerSkin, LookSettings{});
    playerIdle.Set(IdleSettings{});
    playerGaze = CharacterGaze(playerSkin);
    playerHold.Set(playerSkin, playerGait.Find("hold_keg"), playerGait.Find("hold_rope_l"), playerGait.Find("hold_rope_r"),
                   playerGait.Find("hold_lamp"));
    playerArms.Set(playerSkin, {config.GetFloat("motion", "arm_late", 0.030f), config.GetFloat("motion", "hand_late", 0.050f)});
    {
        ArmSwaySettings sway;
        sway.gain = config.GetFloat("motion", "arm_sway", sway.gain);
        sway.swings = config.GetFloat("motion", "arm_swings", sway.swings);
        playerSway.Set(playerSkin, sway);
    }
    playerSteps.Set(playerSkin);
    if (!playerLean.Set(playerSkin, ReadLeanSettings(config)))
    {
        DL_LOG_INFO("Gpu", "traveller: no spine, no lean");
    }
    if (!playerReach.Set(playerSkin))
    {
        DL_LOG_INFO("Gpu", "traveller: carries no camera to take from her back");
    }
}

void Gpu::LoadCast()
{
    std::string rows;
    std::string error;
    std::vector<cast::Member> members;
    if (!tsv::ReadFile("data/cast.tsv", rows, error) || !cast::Parse(rows, members, error))
    {
        DL_LOG_ERROR("Gpu", "data/cast.tsv: %s; the people are placeholders", error.c_str());
    }
    for (cast::Member& member : members)
    {
        if (member.name == "nagi" && !travellerWanted.empty())
        {
            member.file = travellerWanted; // she is the same figure where she is steered and where she is not
        }
    }
    cast.Init(models, members);
    animals.Init(models);
    washing.Init(models);
    smoke.Init(models);
    left.Init(models);
}

void Gpu::Shutdown()
{
    overlay.Shutdown();
    finder.Shutdown();
    photos.Release();
    smaa.Shutdown();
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
