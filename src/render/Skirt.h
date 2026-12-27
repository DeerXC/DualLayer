// Skirt.h - a skirt whose shape follows from the pose of the legs (docs/DESIGN.md 6.7).
// Why:     as simulated cloth it could not be made still: legs, the length of the cloth and the waist each pushed a particle
//          their way every step, and a leg that a step had passed stayed outside. All that is wanted of the skirt is a
//          surface over both legs with a little swing.
// Method:  a pleat is pressed, so it keeps the shape it has at rest and turns whole about the waistband, in an upright plane of
//          its own. What a leg does to one of the 48 columns of the cage is then one number, the angle it is lifted by: each
//          vertex of the hips and the thighs near that plane asks for the angle that puts the pleat outside it, and the most
//          of them counts, up to how far a thigh is raised toward that side. Nothing is pushed out of anything, so no two
//          pushes can fight.
//          Round the skirt a column takes along the few beside it (Spread) and the folds open past them: the front goes up
//          with a leg and the sides hang.
//          Each link has a spring toward the lifted shape or the one at rest, whichever is further out, and stops at the
//          lifted one: cloth a leg has lifted falls back with a swing. The spring is solved in closed form: no substeps, the
//          same at every frame rate.
//          The links by the waist swing faster than those of the hem, so the pleat bends as it falls, and columns side by side
//          draw level.
//          Under a skirt that hangs over the knees the shins ask as the thighs do, and a column may be lifted as far as the ankle is from
//          straight under the hip: the leg that is left behind in a step draws the back of it out.
//          The drawn pleats hang on the cage (SkirtBind), and open as it widens.
// No Windows: tests/test_skirt.cpp checks it as it is.
#pragma once

#include "render/SkinModel.h"

#include <cstdint>
#include <string>
#include <vector>

namespace dl
{

/// [skirt] of the config (read again on F5; app/Gpu.cpp).
struct SkirtSettings
{
    float hang = 0.8f;        ///< 0 the skirt keeps to the hips, 1 it hangs straight down however they tip
    float swing = 2.3f;       ///< 1 / seconds: swings a second of the cloth on its own
    float damping = 0.45f;    ///< 0 swings for ever, 1 falls back without a swing
    float trail = 0.4f;       ///< 0 .. 0.8: how much sooner the waist falls than the middle, and the hem later: 0 a board
    float even = 20.0f;       ///< UNITS: 1 / seconds: how fast columns side by side draw level
    float inertia = 0.35f;    ///< 0 .. 1: how much of the body's change of speed the hem lags behind
    float air = 0.10f;        ///< UNITS: radians a metre a second: how far the air of her own way presses the hem back
    float clearance = 0.009f; ///< metres from the body to the cloth
};

/// Where a drawn vertex hangs on the cage: at the weights `share` of three of its points, `off` metres along the normal there.
struct SkirtBind
{
    std::uint32_t point[3] = {0, 0, 0};
    float share[3] = {1.0f, 0.0f, 0.0f};
    float off = 0.0f;
    float normal[3] = {0.0f, 0.0f, 1.0f}; ///< the drawn normal in the frame of the surface at rest: down, across, out
};

/// The skirt as built once from the model (BuildSkirt). A point of the cage is row * columns + column.
struct SkirtMesh
{
    std::uint32_t firstVertex = 0; ///< the drawn vertices: one run of the model's vertices
    std::uint32_t vertexCount = 0;
    std::uint32_t rows = 0; ///< of the cage
    std::uint32_t columns = 0;
    std::uint32_t band = 0;                ///< the rows down to this one are the waistband, which the hips carry
    std::vector<SkirtBind> binds;          ///< per drawn vertex
    std::vector<std::uint32_t> cageVertex; ///< per point: its vertex in the model
    std::vector<float> rest;               ///< per point: xyz at rest
    std::vector<float> away;               ///< per column: x and z of the level way its plane goes from the waist
    std::vector<float> length;             ///< per point under the band: metres of the link from the point over it
    std::vector<float> angle;              ///< and that link's angle at rest, radians from straight down
    std::vector<float> aside;              ///< and how far it goes out of the column's plane, metres
    std::vector<float> reach;              ///< per column: metres from the waistband to the hem
    std::vector<float> way;                ///< and the angle of the way to the pleat at rest at even steps of that distance
    std::vector<std::uint32_t> body;       ///< the model's vertices the skirt is kept outside of: hips and thighs
    std::vector<float> gap;                ///< per one of them: metres the skirt passes it at rest, the most it is kept away
    int hips = -1;
    int thighs[2] = {-1, -1};
    std::vector<float> along;             ///< per thigh: xyz of the way from the hip to the knee at rest
    bool isLong = false;                  ///< it hangs over the knees: the shins lift it too
    int shins[2] = {-1, -1};
    std::vector<float> hip;               ///< per leg: xyz of the hip at rest
    std::vector<float> ankle;             ///< and of the ankle
};

/// The skirt of `model`: its cage (SkinModel::cage) and the part the joints of the springs called `springName` move, bound to
/// it. False, with `error`, when there is no cage, spring, part or joint, or the part's vertices are not one run.
bool BuildSkirt(const SkinModel& model, const char* springName, SkirtMesh& out, std::string& error);

/// The springs called `springName` taken out of the model: the cage moves their part instead.
void RemoveSprings(SkinModel& model, const char* springName);

/// The skirt of one figure over time.
class Skirt
{
  public:
    /// The shape for the pose `skin` (SkinMatrices) after `dt` seconds; `world` is the figure's place in the world. The first
    /// call, a jump in the world and numbers that are none set the skirt where the pose alone puts it, still.
    void Update(const SkirtMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin, const Affine& world, float dt,
                const SkirtSettings& settings);

    float wind[3] = {0, 0, 0}; ///< UNITS: m/s, the world's axes: the air where the figure stands

    /// Forgets the swing: the next Update takes the pose's own shape.
    void Reset()
    {
        m_angle.clear();
    }

    /// Per drawn vertex, for the vertex shader (t15), in model space: place xyz and 1; normal xyz and 0.
    const std::vector<float>& Drawn() const
    {
        return m_drawn;
    }
    /// Per point of the cage: xyz (model space).
    const std::vector<float>& Cage() const
    {
        return m_cage;
    }

  private:
    std::vector<float> m_angle; ///< per point: the angle of the link to it now, over the one at rest
    std::vector<float> m_speed; ///< and radians a second
    std::vector<float> m_twist; ///< per row of a long skirt under the band: radians its ring stands behind (< 0) or ahead of the hips
    std::vector<float> m_spin;  ///< and radians a second, in the world
    float m_lastYaw = 0.0f;     ///< the way the hips face in the world a frame ago
    std::vector<float> m_cage;
    std::vector<float> m_drawn;
    float m_lastPlace[3] = {}; ///< the waist in the world a frame ago
    float m_lastSpeed[3] = {};
    float m_air[3] = {};       ///< UNITS: m/s: her speed in the world as the air has it, without the bob of the steps

    /// What an Update works out on its way and the next one fills anew. WHY kept: a vector keeps its memory when it is emptied, so after the
    /// first call no frame asks for any (28 times before).
    struct Scratch
    {
        std::vector<V3> body;       ///< per vertex of the body near the skirt: where it is
        std::vector<V3> facing;     ///< and the way it faces
        std::vector<V3> away;       ///< per column: the way out
        std::vector<V3> aside;      ///< and across
        std::vector<float> asks;    ///< per link of one column: the angle the body asks for
        std::vector<float> lift;    ///< per link of every column: the angle it gets, row by row
        std::vector<float> row;     ///< a row of `lift` as it was, while it is written
        std::vector<float> twist;   ///< per row of a long skirt: the turn of its ring
        std::vector<float> flare;   ///< and what the turn throws it out by
        std::vector<float> over;    ///< per column of one row: the angle over the one at rest
        std::vector<float> speeds;  ///< and radians a second
        std::vector<V3> down;       ///< per point of the cage: the way down the cloth
        std::vector<V3> out;        ///< and out of it
    };
    Scratch m_scratch;
};

} // namespace dl
