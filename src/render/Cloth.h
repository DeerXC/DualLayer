// Cloth.h - a skirt as cloth (docs/DESIGN.md 6.7): the skirt's own mesh is a sheet of particles moved by XPBD in small
// steps, pinned at the waist to the skinned body and kept out of the thighs, forearms and hands. It replaces the
// skirt's spring bones, whose six chains left gaps the hands passed through.
//
// XPBD (extended position-based dynamics) in small steps, one iteration each. A substep of h seconds:
//   v += g h;  x_before = x;  x += v h                      predict: inertia and gravity
//   for each constraint C(x) = 0 (or >= 0), one pass:
//     dlambda = -C / (w_a + w_b + alpha / h^2)              w: inverse masses; alpha: compliance (metres per newton)
//     x_a += w_a dlambda grad_a C,  x_b += w_b dlambda grad_b C
//   v = (x - x_before) / h                                   the velocity is what the step did
// The compliance alpha makes a constraint a spring of stiffness 1 / alpha that does not depend on the step or the
// number of iterations (plain PBD's stiffness does); alpha = 0 is a rod. With one iteration a step the lambda of the
// last iteration is always 0, so it is not kept. Many small steps of one iteration converge better than one step of
// many iterations (the error of a step falls with h squared), and cost the same.
// The constraints, in this order each substep:
//   stretch   |x_a - x_b| = rest along each edge of the mesh (compliance [cloth] stretch_compliance)
//   bend      |x_a - x_b| = rest across each edge two triangles share, between their far corners
//   attach    |x - x_anchor| <= the path along the cloth at rest to the nearest pinned particle (long-range
//             attachment): the hem never hangs further from the waist than the cloth is long
//   tether    |x - s| <= [cloth] max_distance * skirt weight, s the particle as the bones would skin it
//   collide   out of every capsule by its radius plus [cloth] thickness (applied last: a hand always wins)
// Each kind of constraint is split into colours (no two constraints of one colour share a particle), solved colour by
// colour; on the GPU a colour is solved in parallel (shaders/cloth.hlsl), and the CPU keeps the same order so that both
// give the same result.
// Space: the figure's model space, as the spring bones keep the figure's root (render/SpringBones.h): walking and
// turning give no swing by themselves; [cloth] inertia of the body's move in the world is put back on the free
// particles each frame, so the hem trails a little.
// No Windows: tests/test_cloth.cpp checks it as it is.
#pragma once

#include "render/SkinModel.h"

#include <cstdint>
#include <string>
#include <vector>

namespace dl
{

/// [cloth] of the config (read again on F5; app/Gpu.cpp).
struct ClothSettings
{
    int substeps = 8;               ///< substeps in 1/60 s (each of one iteration): 8 = steps of 1/480 s
    float stretchCompliance = 0.0f; ///< metres per newton: 0 keeps every edge its length
    float bendCompliance = 2.0e-4f; ///< metres per newton: how soft the folds are (2e-4 keeps the pleats)
    float damping = 2.0f;           ///< 1 / seconds: the share of velocity lost per second
    float inertia = 0.3f;           ///< 0 .. 1: how much of the body's move in the world the cloth lags behind
    float maxDistance = 0.10f;      ///< metres: how far a particle of skirt weight 1 may leave the skinned shape
    float thickness = 0.008f;       ///< metres: the cloth kept this far outside a capsule
    float gravity = 9.81f;          ///< metres per second squared
};

/// A distance constraint between two particles.
struct ClothLink
{
    std::uint32_t a = 0;
    std::uint32_t b = 0;
    float rest = 0.0f; ///< metres: the distance at rest
};

/// A capsule round the bone from one joint to another, which the cloth is kept out of.
struct ClothCapsule
{
    int from = 0;
    int to = 0;
    float radius = 0.0f; ///< metres
};

/// The cloth as built once from the model (BuildSkirt): which particles, which constraints in which colours.
struct ClothMesh
{
    std::uint32_t firstVertex = 0; ///< the drawn vertices of the cloth: one run of the model's vertices
    std::uint32_t vertexCount = 0;
    std::vector<std::uint32_t> particleOf; ///< per drawn vertex of the run: its particle (vertices at one place share)
    std::vector<std::uint32_t> skinVertex; ///< per particle: one model vertex at its place (skinned for its target)
    std::vector<float> rest;               ///< per particle: xyz at rest (model space)
    std::vector<float> inverseMass;        ///< per particle: 0 pinned to the skinned body, 1 free
    std::vector<float> maxDistance;        ///< per particle: the share of [cloth] max_distance (its skirt weight)
    std::vector<ClothLink> stretch;        ///< sorted by colour
    std::vector<std::uint32_t> stretchColours; ///< where each colour starts in stretch, and the end last
    std::vector<ClothLink> bend;
    std::vector<std::uint32_t> bendColours;
    std::vector<ClothLink> attach;        ///< a: the particle, b: its anchor, rest: the path along the cloth
    std::vector<std::uint32_t> triangles; ///< three drawn vertices (of the run) each, as the model draws them
    std::vector<ClothCapsule> capsules;
};

/// The skirt of `model` as cloth: the part whose vertices the joints of the springs called `springName` move (VRoid
/// names the skirt's springs "Skirt"), its vertices welded by place into particles. A particle whose skirt weight is
/// under 0.02 is pinned (the waist band). The capsules: each thigh (upper leg to lower leg, the radius of the VRM's
/// leg colliders), forearm (to the hand) and hand (to the middle finger's tip). False, with `error`, when there is no
/// such spring, part or joint, the part's vertices are not one run, or nothing is free.
bool BuildSkirt(const SkinModel& model, const char* springName, ClothMesh& out, std::string& error);

/// The springs called `springName` taken out of the model: the cloth moves their part instead, and their joints stay
/// where their parents carry them.
void RemoveSprings(SkinModel& model, const char* springName);

/// Splits `links` into colours: no two links of one colour share a particle (greedy, in their order), so that a colour
/// can be solved in parallel. Reorders `links` by colour; `starts` gets where each colour starts, then the end.
void ColourLinks(std::vector<ClothLink>& links, std::vector<std::uint32_t>& starts);

/// The state of one cloth: its particles and their velocities, and the body it was last drawn on.
class Cloth
{
  public:
    /// Steps the cloth through `dt` seconds (held to 0 .. 1/30) in substeps of 1 / (60 substeps) s, what is left
    /// carried on; each substep reads the body blended from the last frame's to this one's. `skin`: the skinning
    /// matrices of this frame (SkinMatrices); `world`: the model's place in the world. The first call, another mesh, a
    /// jump of more than teleportMetres or a pose that is not a number sets the cloth on the skinned body, still.
    void Update(const ClothMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin, const Affine& world,
                float dt, const ClothSettings& settings);

    /// Forget the state: the next Update sets the cloth on the body.
    void Reset()
    {
        m_x.clear();
    }

    /// Per drawn vertex of the run: place xyz, 1, normal xyz, 0 (model space), for the vertex shader (t15). The normal
    /// is the skinned normal turned by as much as the cloth turned the surface there.
    const std::vector<float>& Drawn() const
    {
        return m_drawn;
    }

    /// Per particle xyz (model space), for the tests.
    const std::vector<float>& Particles() const
    {
        return m_x;
    }

    /// Per particle xyz: where the bones would put it this frame, for the tests.
    const std::vector<float>& Targets() const
    {
        return m_target;
    }

    float teleportMetres = 2.0f; ///< UNITS: metres the model may move in one frame before the cloth is set on the body

  private:
    void Substep(const ClothMesh& mesh, const ClothSettings& settings, float h, float along);
    void MakeDrawn(const ClothMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin);

    std::vector<float> m_x;          ///< per particle xyz
    std::vector<float> m_v;          ///< per particle velocity xyz
    std::vector<float> m_target;     ///< per particle: skinned place this frame
    std::vector<float> m_lastTarget; ///< and the last frame
    std::vector<float> m_caps;       ///< per capsule: from xyz, to xyz this frame
    std::vector<float> m_lastCaps;
    std::vector<float> m_drawn;
    std::vector<float> m_now;                ///< per particle: the skinned place at the substep's time
    std::vector<float> m_before;             ///< per particle: where it was before the substep
    float m_gravity[3] = {0.0f, 0.0f, 0.0f}; ///< metres per second squared, in model space
    Affine m_lastWorld;
    float m_leftover = 0.0f; ///< UNITS: seconds not stepped yet
};

} // namespace dl
