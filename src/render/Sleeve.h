// Sleeve.h - the wide sleeves of a kimono: a flat bag of cloth that hangs from the arm (docs/DESIGN.md 6.7).
// Why:     on two spring bones a sleeve was a board that turned with the forearm, and its lower corner went through the skirt. A real one
//          is loose round the arm: however the arm is turned, the bag hangs from it.
// Method:  what is simulated is the one sheet in the middle of the bag, kColumns along the arm by kRows down, its top row held on the
//          axis of the arm. The two layers that are seen lie on both sides of the sheet at their own thickness, so they never
//          cross each other, and a fold of the sheet is a fold of both.
//          The sheet is moved in fixed steps by its own inertia, gravity and the air, then its lengths are put right in a few rounds:
//          down the cloth the length is kept; along the arm it may gather and not stretch; the diagonals keep it from closing like a
//          lattice. It is kept out of the body and of the other sleeve in every round.
//          The motions were made for clothes that lie close: over a sash and a full skirt a hand at the waist sinks in. So before the
//          sleeves each arm is turned at the shoulder until its hand lies on the cloth, as far as it was in and no further.
//          The body is the trunk and the skirt of this frame, as a table: how far out they reach from the middle of the figure at each
//          height and to each side. So the order of a frame is: the legs, the skirt over them, the hands on the skirt, the sleeves over all.
// Rejected: a ball or a capsule for the trunk, as the springs have them: the sash and the skirt are no balls, and a sleeve either sank
//          into them or stood off.
//          HandRoom for the hands, as the traveller has it: it asks five points of a hand and the skirt alone, and here the forearm goes in
//          too, and into the sash.
// No Windows: tests/test_sleeve.cpp checks it as it is.
#pragma once

#include "render/SkinModel.h"
#include "render/Skirt.h"

#include <array>
#include <cstdint>
#include <string>
#include <vector>

namespace dl
{

/// Where a drawn vertex lies on its sleeve.
struct SleeveBind
{
    std::uint32_t side = 0;
    float column = 0.0f;                  ///< 0 .. kColumns - 1, from the shoulder to the wrist
    float row = 0.0f;                     ///< 0 on the axis of the arm .. kRows - 1 at the lower edge; under 0: over the arm
    float over = 0.0f;                    ///< metres over the axis, for those with row 0
    float off = 0.0f;                     ///< metres out of the sheet, to the one side or the other
    float free = 0.0f;                    ///< 0: goes with the joints .. 1: with the sheet
    float normal[3] = {0.0f, 0.0f, 1.0f}; ///< at rest: along the arm, down the cloth, out of the sheet
};

/// The sleeves as built once from the model.
struct SleeveMesh
{
    static constexpr int kColumns = 9;
    static constexpr int kRows = 8;
    std::uint32_t firstVertex = 0; ///< the drawn vertices of both: one run of the model's vertices
    std::uint32_t vertexCount = 0; ///< 0: the model has no such sleeves
    std::vector<SleeveBind> binds; ///< per drawn vertex
    struct Side
    {
        int hangs = -1;                                    ///< the joint whose weight says how free a vertex is
        int arm[2] = {-1, -1};                             ///< the upper and the lower arm
        std::array<std::array<float, 3>, kColumns> top{};  ///< the held row at rest
        std::array<float, kColumns> lower{};               ///< the share of the lower arm in it, 0 .. 1
        std::array<float, kColumns> deep{};                ///< metres from there to the lower edge
        std::array<float, kColumns * kRows> thick{};       ///< metres: half the thickness of the bag
        float down[3] = {0.0f, 0.0f, -1.0f};               ///< the way to the lower edge at rest
        float along = 0.0f;                                ///< metres from a column to the next
    };
    std::array<Side, 2> sides;
    std::array<std::vector<std::uint32_t>, 2> forearms; ///< the model's vertices of each forearm and hand, the sleeve apart
    std::array<std::vector<char>, 2> arm;            ///< per joint: it is the upper arm or hangs from it
    /// A lock of hair that hangs down to the arms: from one joint to the next, or to its tip.
    struct Lock
    {
        std::vector<std::size_t> joints; ///< its own first, then all that hang on it
        float to[3] = {0.0f, 0.0f, 0.0f}; ///< its end at rest, model space
        float radius = 0.0f;
    };
    std::vector<Lock> locks; ///< a joint before those that hang on it
    std::vector<std::uint32_t> trunk; ///< the model's vertices that the sleeves are kept outside of, the skirt apart
    std::vector<std::array<std::uint32_t, 2>> edges; ///< between two of `trunk`, by their places in it
};

/// The sleeves of `model`: what the springs "SleeveLeft" and "SleeveRight" carry (tools/skin/dress.py). False without them; `error` says why
/// when they are there and cannot be used.
bool BuildSleeves(const SkinModel& model, SleeveMesh& out, std::string& error);

/// The two sleeves of one figure over time.
class Sleeves
{
  public:
    static constexpr int kPoints = SleeveMesh::kColumns * SleeveMesh::kRows;

    /// Measures the body for this frame and turns the arms in `skin` so that no hand is in it. Before Update. `skirt`: the points of the
    /// skirt's cage in this frame (Skirt::Cage), `around` of them a row, or none.
    void MakeRoom(const SleeveMesh& mesh, const SkinModel& model, std::vector<Affine>& skin, const std::vector<float>& skirt, std::size_t around);

    /// The shape for the pose `skin` after `dt` seconds. `world`: the figure's place in the world. `wind`: UNITS: m/s in the
    /// world. The first call and a jump set the sleeves hanging still: at once, or with `spread` a share in each call, with nothing in Drawn
    /// that may be shown until Settled. WHY: all of it at once is 9 ms in one frame, which was felt as Nagi came near to Suzu.
    void Update(const SleeveMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin, const Affine& world, const float wind[3], float dt,
                bool spread = false);
    bool Settled() const
    {
        return m_ready && m_settles == 0;
    }

    /// Turns the hair in `skin` outward until it lies on the sleeves, `dt` seconds after the last call. After Update. WHY: a sleeve that gave way
    /// to the hair either let it through or leapt, as the arm holds it; the hair is free to go, and away from the body is always the right way.
    void LayHair(const SleeveMesh& mesh, const SkinModel& model, std::vector<Affine>& skin, float dt);

    void Reset()
    {
        m_ready = false;
    }
    /// Per drawn vertex as Skirt::Drawn: place xyz and 1; normal xyz and 0.
    const std::vector<float>& Drawn() const
    {
        return m_drawn;
    }
    /// The points of the sheet of `side`, row by row (model space).
    const std::array<std::array<float, 3>, kPoints>& Sheet(int side) const
    {
        return m_now[static_cast<std::size_t>(side)];
    }
    /// Metres from the middle of the figure to the outside of its trunk and skirt at height `y`, toward `turn` radians from ahead.
    float Reach(float y, float turn) const;

  private:
    static constexpr int kTurns = 48;    ///< of the table of the body
    static constexpr int kHeights = 56;
    using Points = std::array<std::array<float, 3>, kPoints>;
    using Table = std::array<float, kTurns * kHeights>;

    float Inside(const std::array<float, 3>& p, float margin) const; ///< metres it has to go out, or 0
    void Measure(const SleeveMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin, const std::vector<float>& skirt, std::size_t around);
    void Step(const SleeveMesh& mesh, const std::array<Points, 2>& held, const float down[3], const float wind[3], float drag);
    void Dress(const SleeveMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin);
    void KeepOut(const SleeveMesh::Side& side, std::array<float, 3>& p, std::array<float, 3>& before, int point) const;

    bool m_ready = false;
    int m_settles = 0; ///< steps still to do until the sleeves hang still
    std::array<Points, 2> m_now{};
    std::array<Points, 2> m_before{};
    std::array<Points, 2> m_held{}; ///< where the arm alone would have the sheets, in the last frame
    Table m_body{};                 ///< Reach at the corners of the table
    std::vector<std::array<float, 3>> m_round; ///< scratch of Measure
    std::vector<std::array<float, 3>> m_aside; ///< per lock: how far its end is laid outward now
    float m_widest = 0.0f;          ///< the farthest of it
    Affine m_world;
    float m_leftover = 0.0f; ///< UNITS: seconds that made no step yet
    std::vector<float> m_drawn;
};

/// What the skirt and the sleeves draw as one run of the model's vertices, as the GPU reads it (Models::SetSkinnedCloth); the vertices between
/// the two are skinned as they are (their fourth number is 0). Returns the first vertex of the run.
std::uint32_t JoinCloth(const SkirtMesh& skirtMesh, const Skirt& skirt, const SleeveMesh& sleeveMesh, const Sleeves& sleeves, std::vector<float>& out);

} // namespace dl
