// Cloth.h - a skirt as cloth (docs/DESIGN.md 6.7): a cage, a closed grid of particles over the skirt's outline, moved by
// XPBD in small steps, pinned at the waist to the skinned body and kept out of the thighs, forearms and hands; the
// drawn skirt, with its pleats, is bound to the cage and follows it (ClothBind). The pleats' own vertices as particles were tried first:
// nothing keeps two layers a centimetre apart in order, and the folds came through the faces over them.
// What the folds do to the cloth is in the cage instead: down it keeps its length, round it gives until the pleats
// lie flat (SkinCage::open), so a raised thigh opens the pleats and does not pull the skirt along.
//
// XPBD (extended position-based dynamics) in small steps, one iteration each. A substep of h seconds:
//   v += g h;  x_before = x;  x += v h                      predict: inertia and gravity
//   for each constraint C(x) = 0 (or >= 0), one pass:
//     dlambda = -C / (w_a + w_b + alpha / h^2)              w: inverse masses; alpha: compliance (metres per newton)
//     x_a += w_a dlambda grad_a C,  x_b += w_b dlambda grad_b C
//   v = (x - x_before) / h                                   the velocity is what the step did
// The compliance alpha makes a constraint a spring of stiffness 1 / alpha that does not depend on the step or the
// number of iterations (plain PBD's stiffness does); alpha = 0 asks for a rod, which one iteration a substep reaches
// only in part (an edge stays a little long under a pull: under 1 % standing, a few % with a whole g across it, less
// with more substeps; tests/test_cloth.cpp). With one iteration a step the lambda of the
// last iteration is always 0, so it is not kept. Many small steps of one iteration converge better than one step of
// many iterations (the error of a step falls with h squared), and cost the same.
// The constraints, in this order each substep:
//   stretch   |x_a - x_b| = rest down each column (compliance [cloth] stretch_compliance)
//   soft      |x_a - x_b| = rest round each row, across each cell, and over two cells either way: the pull of the pressed
//             pleats back to their width, the shear and the bending (compliance [cloth] bend_compliance)
//   limit     |x_a - x_b| <= open * rest round each row: the pleats lie flat, and the cloth gives no more;
//             and >= kPressed rest: the pleats lie one on the other and close no further
//   attach    |x - x_anchor| <= the path along the cloth at rest to the nearest pinned particle (long-range
//             attachment): the hem never hangs further from the waist than the cloth is long
//   backstop  n . (x - q) >= min([cloth] thickness, the gap at rest), q the body vertex under the particle and n its
//             normal, both skinned and blended from the last frame's to this one's across the substeps (a body
//             that moves a whole frame's way at once leaves particles past the reach), for a particle at most
//             kBackstopReach under that: the body (a hip, the back of a thigh) stays under the cloth where no capsule
//             reaches. The skirt is skinned mostly to the hips and the body to the legs, so a leg moved back by a
//             clip pokes through even the skinned skirt.
//   collide   out of every capsule by its radius plus [cloth] thickness; the slide along it, against its own move, is
//             taken back by up to [cloth] friction times that push (Coulomb's cone), so a raised thigh keeps the hem
//             it lifts and the cloth does not run up to the hip
//   ceiling   up . (x - waist) <= kCeiling, the waist the pinned particle over it: no hem turns up over the band
//   tether    |x - s| <= [cloth] max_distance * skirt weight, s the particle as the bones would skin it. Applied last:
//             at the lap, where the weight is small, the skinned place is right and the end of a thigh's capsule is
//             not, and a push there would throw neighbours to either side of the leg and tear the cloth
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
    float stretchCompliance = 0.0f; ///< metres per newton: 0 asks every edge to keep its length (nearly kept)
    float bendCompliance = 2.0e-4f; ///< metres per newton: how soft the folds are (2e-4 keeps the pleats)
    float damping = 2.0f;           ///< 1 / seconds: the share of velocity lost per second
    float inertia = 0.3f;           ///< 0 .. 1: how much of the body's move in the world the cloth lags behind
    float maxDistance = 0.07f;      ///< metres: how far a particle of skirt weight 1 may leave the skinned shape
    float friction = 0.5f;          ///< the cloth on a capsule: the slide taken back, in depths it was pushed out by
    float thickness = 0.008f;       ///< metres: the cloth kept this far outside a capsule and over the body (backstop)
    float gravity = 9.81f;          ///< metres per second squared
};

/// A distance constraint between two particles.
struct ClothLink
{
    std::uint32_t a = 0;
    std::uint32_t b = 0;
    float rest = 0.0f;  ///< metres: the distance at rest
    float least = 0.0f; ///< metres: of a limit, how near the two may come (rest is then how far apart)
};

/// A capsule round the bone from one joint to another, which the cloth is kept out of.
struct ClothCapsule
{
    int from = 0;
    int to = 0;
    float radius = 0.0f; ///< metres
    float lap = 0.0f;    ///< a thigh: -1 the left one, 1 the right (Cloth::DrawOverThighs); 0 no thigh
};

constexpr std::uint32_t kNoUnder = 0xFFFFFFFFu; ///< a particle with no body under it (ClothMesh::under)
/// UNITS: metres. The backstop pushes a particle only this far under its plane: the body moves a few millimetres a
/// substep, so a particle deeper than this has gone past the limb (a thigh swung away), where a push would throw it
/// across the limb, past the tether. KEEP IN SYNC: CLOTH_BACKSTOP_REACH in shaders/cloth.hlsl.
constexpr float kBackstopReach = 0.02f;

/// Where a drawn vertex hangs on the cage: at the weights `share` of three particles, `off` metres along the surface's normal
/// blended by the same weights (the pleats' folds lie under the cage).
struct ClothBind
{
    std::uint32_t particle[3] = {0, 0, 0};
    float share[3] = {1.0f, 0.0f, 0.0f};
    float off = 0.0f;
};

/// The cloth as built once from the model (BuildSkirt): which particles, which constraints in which colours.
struct ClothMesh
{
    std::uint32_t firstVertex = 0; ///< the drawn vertices of the cloth: one run of the model's vertices
    std::uint32_t vertexCount = 0;
    std::uint32_t columns = 0;             ///< of the cage: particle i + columns lies under particle i
    std::uint32_t band = 0;                ///< the lowest row of it that is all pinned: the waist hangs the cloth there
    std::vector<ClothBind> binds;          ///< per drawn vertex of the run: where it hangs on the cage
    std::vector<std::uint32_t> skinVertex; ///< per particle: its vertex of the cage (skinned for its target)
    std::vector<float> rest;               ///< per particle: xyz at rest (model space)
    std::vector<float> inverseMass;        ///< per particle: 0 pinned to the skinned body, 1 free
    std::vector<float> maxDistance;        ///< per particle: the share of [cloth] max_distance (its skirt weight)
    std::vector<std::uint32_t> under;      ///< per particle: the model vertex of the body under it, or kNoUnder
    std::vector<float> underGap;           ///< per particle: its distance over that vertex's plane at rest
    std::vector<ClothLink> stretch;        ///< sorted by colour
    std::vector<std::uint32_t> stretchColours; ///< where each colour starts in stretch, and the end last
    std::vector<ClothLink> soft;
    std::vector<std::uint32_t> softColours;
    std::vector<ClothLink> limit; ///< rest: the most the two may be apart
    std::vector<std::uint32_t> limitColours;
    std::vector<ClothLink> attach;        ///< a: the particle, b: its anchor, rest: the path along the cloth
    std::vector<std::uint32_t> triangles; ///< three particles each: the cage's surface, its front outward
    std::vector<ClothCapsule> capsules;
};

/// The skirt of `model` as cloth: its cage (SkinModel::cage) as the particles, and the part whose vertices the joints of
/// the springs called `springName` move (VRoid names the skirt's springs "Skirt") as what is drawn, each vertex bound to
/// the triangle of the cage over it. A particle whose skirt weight is under 0.02 is pinned (the waist band). The capsules:
/// each thigh (upper leg to lower leg, the radius of the VRM's leg colliders), forearm (to the hand) and hand (to the
/// middle finger's tip). False, with `error`, when there is no cage, spring, part or joint, the part's vertices are not one
/// run, or nothing is free.
bool BuildSkirt(const SkinModel& model, const char* springName, ClothMesh& out, std::string& error);

/// The cage `x` (per particle xyz) as the drawn skirt hangs on it: kSmoothPasses times each free particle goes half way to the
/// middle of its neighbours (at the hem to that of the two beside it). The cloth folds along its cells, 4 cm tall, and
/// a sharp bend showed them as a zigzag down every pleat; the particles themselves stay as solved.
std::vector<float> SmoothCage(const ClothMesh& mesh, const std::vector<float>& x);
constexpr int kSmoothPasses = 2; ///< KEEP IN SYNC: CLOTH_SMOOTH_PASSES in shaders/cloth.hlsl

/// The springs called `springName` taken out of the model: the cloth moves their part instead, and their joints stay
/// where their parents carry them.
void RemoveSprings(SkinModel& model, const char* springName);

/// Splits `links` into colours: no two links of one colour share a particle (greedy, in their order), so that a colour
/// can be solved in parallel. Reorders `links` by colour; `starts` gets where each colour starts, then the end.
void ColourLinks(std::vector<ClothLink>& links, std::vector<std::uint32_t>& starts);

/// What a frame's substeps need besides the mesh, worked out by Cloth::Update for a solver on the GPU
/// (shaders/cloth.hlsl): how many substeps, when each falls in the frame, and the body's move in the world.
struct ClothSchedule
{
    bool fresh = true; ///< the cloth starts on the body, still (the first frame, a jump, a broken pose)
    int steps = 0;     ///< substeps this frame
    float h = 0.0f;    ///< UNITS: seconds of a substep
    float startLeftover =
        0.0f;             ///< UNITS: seconds carried from the last frame: substep k (from 1) ends at k h minus this
    float dt = 0.0f;      ///< UNITS: seconds of the frame, held to 0 .. 1/30
    float inertia = 0.0f; ///< the share of `move` put on the free particles
    Affine move;          ///< the body's move in the world since the last frame, in this frame's model space
    float gravity[3] = {0.0f, 0.0f, 0.0f}; ///< metres per second squared, in model space
};

/// Where substep k (from 1) of a frame falls in it: 0 at the frame's start, 1 at its end (1 when the frame takes no
/// time); the body and the capsules of that substep are blended from the last frame's to this one's by it.
float SubstepAlong(const ClothSchedule& plan, int k);

/// `v` turned by the turn that takes unit `from` to unit `to`, into `out`: the smallest one (Rodrigues); when they are
/// nearly opposite, round the axis square to `from` nearest `v`'s own part square to it; a zero `from` or `to` (the
/// sum of a fan of triangles with no area) leaves `v` as it is.
void TurnNormal(const float from[3], const float to[3], const float v[3], float out[3]);

/// Out of the capsule a b to `keepOut` from its axis, along the line from the nearest point of the axis; a point on
/// the axis (no line) goes toward `side` (the particle's skinned place) square to the axis, or any way square to it.
void PushOutOfCapsule(float x[3], const float a[3], const float b[3], float keepOut, const float side[3]);

/// `settings` with every number that is not finite put back to its default, and each held to the range it can mean
/// (no negative compliance, damping, distance or thickness; inertia 0 .. 1; substeps 1 .. 64). A NaN once in the
/// particles stays there for good, as nothing resets a cloth whose pose is a number.
ClothSettings Sane(const ClothSettings& settings);

/// Per drawn vertex of the run, its normal xyz as the skinning matrices turn it (the vertex shader's blend).
void SkinNormals(const ClothMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin,
                 std::vector<float>& out);

/// The state of one cloth: its particles and their velocities, and the body it was last drawn on.
class Cloth
{
  public:
    /// Steps the cloth through `dt` seconds (held to 0 .. 1/30; not a number: 0) in substeps of 1 / (60 substeps) s, what is left
    /// carried on; each substep reads the body blended from the last frame's to this one's. `skin`: the skinning
    /// matrices of this frame (SkinMatrices); `world`: the model's place in the world. The first call, another mesh, a
    /// jump of more than teleportMetres or teleportDegrees, a particle's target moved more than cutMetres, a pose or a world that is not a number, or particles that are not (after a
    /// step) set the cloth on the skinned body, still. The settings are taken through Sane.
    /// `solveHere` false: only what a solver on the GPU needs is worked out (Schedule, the targets, the capsules, the
    /// skinned normals); the particles and Drawn are the GPU's.
    void Update(const ClothMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin, const Affine& world,
                float dt, const ClothSettings& settings, bool solveHere = true);

    /// Forget the state: the next Update sets the cloth on the body.
    void Reset()
    {
        m_x.clear();
    }

    /// Per drawn vertex of the run, for the vertex shader (t15), in model space: place xyz, then 1 when the cloth moves
    /// it or 0 when it hangs on pinned particles alone (the shader skins such a vertex as it is, normal too); normal xyz, 0.
    /// The normal is the skinned normal turned by as much as the cloth turned the cage there (TurnNormal).
    const std::vector<float>& Drawn() const
    {
        return m_drawn;
    }

    /// Per particle xyz (model space), for the tests.
    const std::vector<float>& Particles() const
    {
        return m_x;
    }

    /// Per particle velocity xyz (model space), for a check of the GPU's cloth.
    const std::vector<float>& Velocities() const
    {
        return m_v;
    }

    /// Per particle xyz: where the bones put it this frame, and the last frame.
    const std::vector<float>& Targets() const
    {
        return m_target;
    }
    const std::vector<float>& LastTargets() const
    {
        return m_lastTarget;
    }
    /// Per capsule: its two ends xyz this frame, and the last frame.
    const std::vector<float>& Caps() const
    {
        return m_caps;
    }
    const std::vector<float>& LastCaps() const
    {
        return m_lastCaps;
    }
    /// Per drawn vertex of the run: its normal xyz as the bones turn it (the vertex shader's blend).
    const std::vector<float>& SkinnedNormals() const
    {
        return m_skinned;
    }
    /// Per particle: the cage's normal xyz as the bones have it, smoothed as the drawn cage is.
    const std::vector<float>& BodyNormals() const
    {
        return m_bodyNormals;
    }
    /// Per particle: the body vertex under it, skinned (xyz) and its skinned normal (xyz); zeros without one.
    const std::vector<float>& Under() const
    {
        return m_under;
    }
    const std::vector<float>& LastUnder() const
    {
        return m_lastUnder;
    }
    const ClothSchedule& Schedule() const
    {
        return m_schedule;
    }

    float teleportMetres = 2.0f; ///< UNITS: metres the model may move in one frame before the cloth is set on the body
    float teleportDegrees = 60.0f; ///< UNITS: degrees it may turn in one frame (a snap turn on the spot)
    float cutMetres = 0.3f;        ///< UNITS: metres a skinned particle may move in one frame (a cut between poses)

  private:
    /// Moves the targets of the lap down a raised thigh: skinning leaves the hem at 22 cm of a thigh of 35 cm however far
    /// it is raised, though the cloth over the bent hip has slack to give, so the hem would lie at the hip in a climb.
    void DrawOverThighs(const ClothMesh& mesh);
    void Substep(const ClothMesh& mesh, const ClothSettings& settings, float h, float along, float alongBefore);
    void MakeDrawn(const ClothMesh& mesh);

    std::vector<float> m_x;          ///< per particle xyz
    std::vector<float> m_v;          ///< per particle velocity xyz
    std::vector<float> m_target;     ///< per particle: skinned place this frame
    std::vector<float> m_lastTarget; ///< and the last frame
    std::vector<float> m_caps;       ///< per capsule: from xyz, to xyz this frame
    std::vector<float> m_lastCaps;
    std::vector<float> m_drawn;
    std::vector<float> m_skinned; ///< per drawn vertex: the skinned normal
    std::vector<float> m_bodyNormals;
    std::vector<float> m_under;   ///< per particle: the body vertex under it and its normal, skinned
    std::vector<float> m_lastUnder; ///< and the last frame's, blended with it across the substeps as the targets are
    ClothSchedule m_schedule;
    std::vector<float> m_now;                ///< per particle: the skinned place at the substep's time
    std::vector<float> m_before;             ///< per particle: where it was before the substep
    float m_gravity[3] = {0.0f, 0.0f, 0.0f}; ///< metres per second squared, in model space
    Affine m_lastWorld;
    float m_leftover = 0.0f; ///< UNITS: seconds not stepped yet
};

} // namespace dl
