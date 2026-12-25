// CharacterGaze.h - a character's eyes turned toward a target (VRM 1.0 VRMC_vrm lookAt, type "bone"; docs/DESIGN.md
// 6.7): the angle to the target is found in the head's frame, as the head is turned now, and each eye turns by the
// spec's range maps, which hold how far an eye turns for an angle (VRoid's turn an eye less toward the nose than
// away).
// Space: the game's model space, the figure facing +Z with +X its right and +Y up. Yaw > 0: the target to the figure's
// right; pitch > 0: above. The type "expression" (lookUp .. lookRight as expressions) is not done: VRoid writes bones.
// Header-only and with no Windows, so tests/test_gaze.cpp checks it as it is.
#pragma once

#include "render/SkinClip.h"
#include "render/SkinModel.h"

#include <algorithm>
#include <cmath>
#include <vector>

namespace dl
{

/// VRM 1.0's range map: the angle (degrees) held to inputMax, scaled so that inputMax gives outputScale; the sign is
/// kept. A map with no input range (0) gives all of outputScale for any angle but 0.
inline float RangeMapped(float degrees, const SkinRangeMap& map)
{
    // the spec divides by max(0.001, inputMax): a map whose input is 0 turns the eye all of outputScale for any angle
    // but 0 (a map not a number is taken as 0 too)
    const float input = map.inputMax > 0.001f ? map.inputMax : 0.001f;
    const float turned = std::min(std::fabs(degrees), input) / input * map.outputScale;
    return degrees < 0.0f ? -turned : turned;
}

/// Where a target is seen from the look-at's origin (one point between the eyes, VRM's offsetFromHeadBone), in
/// degrees in the head's frame (see the header comment for the signs).
struct GazeAngles
{
    float yaw = 0.0f;
    float pitch = 0.0f;
};

/// The eyes of one character. Use: one per drawn character; Apply every frame after the pose (it turns the eyes alone, which carry no spring),
/// before SkinMatrices.
class CharacterGaze
{
  public:
    CharacterGaze() = default;

    /// Finds the head and the two eyes (VRM humanoid names) of `model`; without the bone look-at or without them it
    /// does nothing.
    explicit CharacterGaze(const SkinModel& model)
    {
        m_head = FindJoint(model, "head");
        m_eyes[0] = FindJoint(model, "leftEye");
        m_eyes[1] = FindJoint(model, "rightEye");
        m_ready = model.lookAt.type == LookAtType::Bone && m_head >= 0 && (m_eyes[0] >= 0 || m_eyes[1] >= 0);
        if (m_ready)
        {
            m_headRest = RestGlobals(model)[static_cast<std::size_t>(m_head)];
        }
    }

    bool Ready() const
    {
        return m_ready;
    }

    /// Sets the eyes' turns in `turns` (as SkinMatrices takes them) toward `target` (world) for the model placed at
    /// `world`, in place of the pose's; with no target (nullptr) they keep the pose's turns. A target behind the head
    /// brings them back ahead (behindFrom, behindTo). The angles are kept for Angles.
    void Apply(const SkinModel& model, std::vector<Affine>& turns, const Affine& world, const float* target)
    {
        m_angles = GazeAngles{};
        if (!m_ready || target == nullptr)
        {
            return;
        }
        turns.resize(model.joints.size());
        // the head as the pose has it, in the world; the eyes look from the look-at's offset in it
        const Affine head = Compose(PoseGlobals(model, turns)[static_cast<std::size_t>(m_head)], world);
        float from[3];
        TransformPoint(head, model.lookAt.offset, from);
        const float toTarget[3] = {target[0] - from[0], target[1] - from[1], target[2] - from[2]};
        // into the head's frame: how the head has turned since rest (rest^-1 * now), undone; its turning rows only,
        // as for a direction. A turn's inverse is its transpose, so the rows are read as columns.
        const Affine turned = Compose(Inverse(m_headRest), head);
        float d[3];
        for (int c = 0; c < 3; ++c)
        {
            d[c] = toTarget[0] * turned.m[c][0] + toTarget[1] * turned.m[c][1] + toTarget[2] * turned.m[c][2];
        }
        const float kDegreesPerRadian = 57.2957795f;
        m_angles.yaw = std::atan2(d[0], d[2]) * kDegreesPerRadian;
        m_angles.pitch = std::atan2(d[1], std::sqrt(d[0] * d[0] + d[2] * d[2])) * kDegreesPerRadian;
        // a target behind the head cannot be seen: past behindFrom degrees to either side the eyes come back ahead,
        // all the way at behindTo, so they do not swing from one side to the other as the target passes behind
        const float seen = std::clamp((behindTo - std::fabs(m_angles.yaw)) / (behindTo - behindFrom), 0.0f, 1.0f);
        // the range maps: toward the right the right eye turns away from the nose (outer), the left toward it (inner)
        const SkinLookAt& look = model.lookAt;
        const float pitch =
            seen * RangeMapped(m_angles.pitch, m_angles.pitch >= 0.0f ? look.verticalUp : look.verticalDown);
        for (int side = 0; side < 2; ++side) // 0 the left eye, 1 the right
        {
            if (m_eyes[side] < 0)
            {
                continue;
            }
            const bool outward = (side == 1) == (m_angles.yaw >= 0.0f);
            const float yaw = seen * RangeMapped(m_angles.yaw, outward ? look.horizontalOuter : look.horizontalInner);
            // round the model's axes as they are in the eye at rest (so the eye turns within the head): a turn round
            // +Y takes +Z toward +X (right), a turn round +X takes +Z down, hence the pitch's minus
            const float up[3] = {0.0f, 1.0f, 0.0f};
            const float across[3] = {1.0f, 0.0f, 0.0f};
            const Affine gaze = Compose(TurnInModelSpace(model, m_eyes[side], across, -pitch / kDegreesPerRadian),
                                        TurnInModelSpace(model, m_eyes[side], up, yaw / kDegreesPerRadian));
            // VRM: the look-at sets the eye's turn, in place of any the clip gave it
            turns[static_cast<std::size_t>(m_eyes[side])] = gaze;
        }
    }

    /// Eases the eyes of `turns`, as Apply or the clip has them, from where they were a call and `dt` ago, with the time constant
    /// `seconds`: for who looks from one to another. WHY after Apply: whatever set them, also a look that ends, passes here.
    void Ease(std::vector<Affine>& turns, float dt, float seconds)
    {
        const float follow = 1.0f - std::exp(-dt / seconds);
        for (int side = 0; side < 2; ++side)
        {
            if (m_eyes[side] >= 0 && static_cast<std::size_t>(m_eyes[side]) < turns.size())
            {
                Affine& eye = turns[static_cast<std::size_t>(m_eyes[side])];
                m_eased[side] = Slerp(m_eased[side], AffineToQuat(eye), follow);
                eye = QuatToAffine(m_eased[side]);
            }
        }
    }

    float behindFrom = 90.0f; ///< UNITS: degrees to the side past which the eyes come back ahead (Apply)
    float behindTo = 120.0f;  ///< UNITS: degrees to the side where they are back ahead

    /// The angles to the target of the last Apply (0 with no target), before the range maps.
    GazeAngles Angles() const
    {
        return m_angles;
    }

  private:
    bool m_ready = false;
    int m_head = -1;
    int m_eyes[2] = {-1, -1}; ///< the left eye, the right eye
    Affine m_headRest;        ///< the head in model space at rest
    GazeAngles m_angles;
    Quat m_eased[2];          ///< the eyes of the last Ease
};

} // namespace dl
