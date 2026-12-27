// GpuFigure.cpp - the figures each frame (app/Gpu.h): the traveller's pose from her motion through the layers over the clips, her skirt, her camera,
//                 where her hands are, and the joints written down by --play.
#include "app/Gpu.h"

#include "core/Log.h"
#include "render/SkinModel.h"

#include <algorithm>
#include <chrono>
#include <cmath>

namespace dl
{
namespace
{
constexpr float kSwayRadians = 0.35f; // how far each joint of the test figure sways
constexpr float kRhythmRate = 2.0f;    // 1 / seconds: how fast the gait finds the rhythm of the treads (render/StepPlan.h Early)
constexpr int kSkirtLogFrames = 600;  // the log tells the skirt's cost once in so many frames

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
    playerSprings.wind[0] = m.wind.x, playerSprings.wind[1] = m.wind.y, playerSprings.wind[2] = m.wind.z;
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
    if (playerSleeveMesh.vertexCount > 0)
    {
        const float air[3] = {m.wind.x, m.wind.y, m.wind.z};
        playerSleeves.MakeRoom(playerSleeveMesh, playerSkin, playerSkinPose, playerSkirt.Cage(), playerSkirtMesh.columns);
        playerSleeves.Update(playerSleeveMesh, playerSkin, playerSkinPose, PlacedAt(feet, m.yaw), air, m.dt);
        playerSleeves.LayHair(playerSleeveMesh, playerSkin, playerSkinPose, m.dt);
        const std::uint32_t first = JoinCloth(playerSkirtMesh, playerSkirt, playerSleeveMesh, playerSleeves, playerCloth);
        models.SetSkinnedCloth(playerSkinIndex, first, static_cast<std::uint32_t>(playerCloth.size() / 8), playerCloth);
        return;
    }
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
        for (std::size_t s = 0; s < playerSkin.springs.size(); ++s)
        {
            const char* name = playerSkin.springs[s].name.c_str(); // the end of its first bone, and where it would be if nothing swung
            std::fprintf(out, "\t%s%zu.x\t%s%zu.y\t%s%zu.z\tstill%zu.x\tstill%zu.y\tstill%zu.z", name, s, name, s, name, s, s, s, s);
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
    for (const SkinSpring& spring : playerSkin.springs)
    {
        const SkinSpringJoint& first = spring.joints.front();
        float bound[3] = {};
        TransformPoint(Inverse(playerSkin.joints[static_cast<std::size_t>(first.joint)].inverseBind), first.tail, bound);
        for (const int j : {first.joint, playerSkin.joints[static_cast<std::size_t>(first.joint)].parent})
        {
            float inModel[3] = {};
            float inWorld[3] = {};
            TransformPoint(playerSkinPose[static_cast<std::size_t>(std::max(j, 0))], bound, inModel);
            TransformPoint(placed, inModel, inWorld);
            write(inWorld);
        }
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
} // namespace dl
