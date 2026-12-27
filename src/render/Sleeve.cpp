// Sleeve.cpp - the wide sleeves of a kimono as sheets that hang from the arms (render/Sleeve.h).
#include "render/Sleeve.h"

#include <algorithm>
#include <cmath>
#include <set>

namespace dl
{

namespace
{

using P3 = std::array<float, 3>;
constexpr int kColumns = SleeveMesh::kColumns;
constexpr int kRows = SleeveMesh::kRows;
constexpr float kPi = 3.14159265f;
constexpr float kStep = 1.0f / 120.0f;  ///< UNITS: seconds
constexpr int kMostSteps = 6;           ///< a frame: a long one slows the cloth and does not throw it
constexpr int kRounds = 10;             ///< in which the lengths of a step are put right
constexpr int kSettles = 90;            ///< steps after a jump, unseen, in thicker air: it hangs still after them
constexpr int kSettlesACall = 10;      ///< of them in a call that spreads them: 1 ms
constexpr float kGravity = 9.81f;       ///< UNITS: metres a second squared
constexpr float kDrag = 0.022f;         ///< the part of its speed that the air takes in a step. TUNE: 0.01 silk that swings on, 0.05 heavy cotton
constexpr float kCatches = 0.35f;       ///< the part of a wind that gets hold of it: two layers of heavy cloth, edge on to most of it
constexpr float kSettleDrag = 0.07f;    ///< the same while it settles
constexpr float kShape = 1.5f;          ///< UNITS: 1 / seconds squared: how the sewn shape draws it back to where the arm has it
constexpr float kGathers = 0.45f;             ///< the least share of its width a piece of cloth gathers to along the arm
constexpr float kSkews = 0.74f;         ///< and of its diagonal
constexpr float kBends = 0.88f;         ///< the least share of two links that lies between their ends: how round a fold is
constexpr float kStiff = 0.02f;         ///< the part of a bend that a round takes out: heavy cloth lies in few broad folds, thin cloth in many. TUNE: from 0.1 on
                                        ///< the sleeve of a bent arm spreads flat in the plane of the arm and does not hang
constexpr float kRubs = 0.25f;          ///< the part of its way over the body that a touching point loses in a step
constexpr float kApart = 0.028f;        ///< UNITS: metres between the two sleeves
constexpr float kFar = 1.0e9f;
constexpr float kLeast = 0.004f;        ///< UNITS: metres between a layer and the body
constexpr float kBeside = 0.04f;         ///< UNITS: metres: hair this near beside a point of a sleeve lies on it, and at twice that no more
constexpr float kOver = 0.08f;           ///< UNITS: metres: a sleeve this much farther out is one the hair lies on, and at twice that one it hangs behind
constexpr float kLays = 0.08f;           ///< UNITS: seconds in which hair comes to lie on a sleeve
constexpr float kOutMost = 0.03f;       ///< UNITS: metres a round moves a point out of the body
constexpr float kHandMost = 0.08f;       ///< UNITS: metres a hand is taken out of the body
constexpr float kRound = 0.03f;          ///< UNITS: metres: from here to twice as deep it is taken out to its own side
constexpr int kTurnsOut = 4;             ///< the most turns of an arm a frame for that
constexpr float kFast = 0.05f;           ///< UNITS: metres a point goes in a step at the most: 6 m/s
constexpr float kUnder = 0.03f;          ///< UNITS: metres under the outside of the trunk from which on it is never seen
constexpr float kGrain = 0.012f;         ///< UNITS: metres: of the vertices of an arm this near to each other one is asked
constexpr float kJump = 0.6f;           ///< UNITS: metres in a frame that are no walk
constexpr float kLow = 0.06f;           ///< UNITS: metres: the lowest row of the table of the body ..
constexpr float kHigh = 0.026f;         ///< .. and from one to the next
constexpr float kElbow = 0.05f;         ///< UNITS: metres to each side of the elbow over which the one arm hands over to the other

P3 operator+(const P3& a, const P3& b)
{
    return {a[0] + b[0], a[1] + b[1], a[2] + b[2]};
}
P3 operator-(const P3& a, const P3& b)
{
    return {a[0] - b[0], a[1] - b[1], a[2] - b[2]};
}
P3 operator*(const P3& a, float s)
{
    return {a[0] * s, a[1] * s, a[2] * s};
}
float Dot(const P3& a, const P3& b)
{
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}
P3 Cross(const P3& a, const P3& b)
{
    return {a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]};
}
float Length(const P3& a)
{
    return std::sqrt(Dot(a, a));
}
P3 Unit(const P3& a, const P3& otherwise = {0.0f, 1.0f, 0.0f})
{
    const float l = Length(a);
    return l > 1.0e-7f ? a * (1.0f / l) : otherwise;
}
P3 Place(const Affine& a, const P3& p)
{
    P3 out;
    TransformPoint(a, p.data(), out.data());
    return out;
}
P3 Turned(const Affine& a, const P3& v)
{
    return Place(a, v) - Place(a, {});
}
P3 Origin(const Affine& a)
{
    return {a.m[3][0], a.m[3][1], a.m[3][2]};
}
float Smooth(float t)
{
    t = std::clamp(t, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}
std::size_t At(int row, int column)
{
    return static_cast<std::size_t>(row * kColumns + column);
}

/// The turn by `angle` about `axis` through `centre`.
Affine Turn(const P3& axis, float angle, const P3& centre)
{
    const float c = std::cos(angle);
    const float s = std::sin(angle);
    const auto turned = [&](const P3& v) { return v * c + Cross(axis, v) * s + axis * (Dot(axis, v) * (1.0f - c)); };
    const P3 rows[4] = {turned({1.0f, 0.0f, 0.0f}), turned({0.0f, 1.0f, 0.0f}), turned({0.0f, 0.0f, 1.0f}), centre - turned(centre)};
    Affine out;
    for (int r = 0; r < 4; ++r)
    {
        std::copy(rows[r].begin(), rows[r].end(), out.m[r]);
    }
    return out;
}

/// Moves two points along the line between them until their distance is within `least` .. `most`. `a` is held when `fixed`.
void Keep(P3& a, P3& b, bool fixed, float least, float most, float share = 1.0f)
{
    const P3 way = b - a;
    const float now = Length(way);
    const float to = std::clamp(now, least, most);
    if (now < 1.0e-7f || to == now)
    {
        return;
    }
    const P3 move = way * ((to - now) / now * share);
    a = fixed ? a : a - move * 0.5f;
    b = b + move * (fixed ? 1.0f : 0.5f);
}

/// Takes `share` of the bend out of three points in a row. What the middle one gains the outer two give, so the cloth as a whole is not moved.
void Straighten(P3& a, P3& b, P3& c, bool fixed, float share)
{
    const P3 bend = ((a + c) * 0.5f - b) * (0.5f * share);
    b = b + bend;
    a = fixed ? a : a - bend * 0.5f;
    c = c - bend * 0.5f;
}

/// The weights of four points in a row for the curve from the second (`t` 0) to the third (1), and those of its slope: a Catmull-Rom spline. It goes
/// through its points, and at each its slope is half the way from the point before to the one after, so the pieces join with no crease.
void Curve(float t, float at[4], float slope[4])
{
    const float t2 = t * t;
    const float t3 = t2 * t;
    const float a[4] = {0.5f * (-t3 + 2 * t2 - t), 0.5f * (3 * t3 - 5 * t2 + 2), 0.5f * (-3 * t3 + 4 * t2 + t), 0.5f * (t3 - t2)};
    const float s[4] = {0.5f * (-3 * t2 + 4 * t - 1), 0.5f * (9 * t2 - 10 * t), 0.5f * (-9 * t2 + 8 * t + 1), 0.5f * (3 * t2 - 2 * t)};
    std::copy_n(a, 4, at);
    std::copy_n(s, 4, slope);
}

/// The point `i` of a line of `n` points, and past its ends where the line would go on.
template <typename Get>
P3 Past(Get get, int i, int n)
{
    return i < 0 ? get(0) * 2.0f - get(1) : i >= n ? get(n - 1) * 2.0f - get(n - 2) : get(i);
}

/// A sheet with one more point past each end of its rows and columns.
using Wide = std::array<P3, static_cast<std::size_t>((kColumns + 2) * (kRows + 2))>;
Wide Widened(const std::array<P3, Sleeves::kPoints>& sheet)
{
    Wide out;
    for (int r = 0; r < kRows + 2; ++r)
    {
        for (int c = 0; c < kColumns + 2; ++c)
        {
            const auto in = [&](int k) { return Past([&](int n) { return sheet[At(k, n)]; }, c - 1, kColumns); };
            out[static_cast<std::size_t>(r * (kColumns + 2) + c)] = Past(in, r - 1, kRows);
        }
    }
    return out;
}

/// The sheet at a column and a row between its points: the place, and the ways along the arm and down.
void Surface(const Wide& sheet, float column, float row, P3& p, P3& along, P3& down)
{
    const int c = std::clamp(static_cast<int>(column), 0, kColumns - 2);
    const int r = std::clamp(static_cast<int>(row), 0, kRows - 2);
    float across[4];
    float acrossSlope[4];
    float deep[4];
    float deepSlope[4];
    Curve(column - static_cast<float>(c), across, acrossSlope);
    Curve(row - static_cast<float>(r), deep, deepSlope);
    p = along = down = {};
    for (int i = 0; i < 4; ++i)
    {
        for (int j = 0; j < 4; ++j)
        {
            const P3& q = sheet[static_cast<std::size_t>((r + j) * (kColumns + 2) + c + i)];
            p = p + q * (across[i] * deep[j]);
            along = along + q * (acrossSlope[i] * deep[j]);
            down = down + q * (across[i] * deepSlope[j]);
        }
    }
}

/// False when a number of the sheets is none.
bool Sound(const std::array<std::array<P3, Sleeves::kPoints>, 2>& sheets)
{
    return std::all_of(sheets.begin(), sheets.end(), [](const auto& sheet) { return std::all_of(sheet.begin(), sheet.end(), [](const P3& p) { return std::isfinite(p[0] + p[1] + p[2]); }); });
}

/// Where the arm alone has the sheet: the held row on its axis, the rest as sewn.
void Held(const SleeveMesh::Side& side, const std::vector<Affine>& skin, std::array<P3, Sleeves::kPoints>& out)
{
    const Affine& upper = skin[static_cast<std::size_t>(side.arm[0])];
    const Affine& lower = skin[static_cast<std::size_t>(side.arm[1])];
    for (int c = 0; c < kColumns; ++c)
    {
        const std::size_t k = static_cast<std::size_t>(c);
        for (int r = 0; r < kRows; ++r)
        {
            const P3 rest = side.top[k] + P3{side.down[0], side.down[1], side.down[2]} * (side.deep[k] * static_cast<float>(r) / static_cast<float>(kRows - 1));
            out[At(r, c)] = Place(upper, rest) * (1.0f - side.lower[k]) + Place(lower, rest) * side.lower[k];
        }
    }
}

} // namespace

bool BuildSleeves(const SkinModel& model, SleeveMesh& out, std::string& error)
{
    SleeveMesh mesh;
    const char* const names[2] = {"SleeveLeft", "SleeveRight"};
    const char* const arms[2][3] = {{"leftUpperArm", "leftLowerArm", "leftHand"}, {"rightUpperArm", "rightLowerArm", "rightHand"}};
    P3 elbow[2];
    P3 along[2];
    P3 out0[2];
    for (std::size_t s = 0; s < 2; ++s)
    {
        SleeveMesh::Side& side = mesh.sides[s];
        const auto spring = std::find_if(model.springs.begin(), model.springs.end(), [&](const SkinSpring& one) { return one.name == names[s] && !one.joints.empty(); });
        if (spring == model.springs.end())
        {
            return false;
        }
        side.hangs = spring->joints[0].joint;
        side.arm[0] = FindJoint(model, arms[s][0]);
        side.arm[1] = FindJoint(model, arms[s][1]);
        const int hand = FindJoint(model, arms[s][2]);
        if (side.arm[0] < 0 || side.arm[1] < 0 || hand < 0)
        {
            error = "the model has sleeves and no arms";
            return false;
        }
        const auto rest = [&](int joint) { return Inverse(model.joints[static_cast<std::size_t>(joint)].inverseBind); };
        const float* tail = spring->joints[0].tail;
        elbow[s] = Origin(rest(side.arm[1]));
        along[s] = Unit(Origin(rest(hand)) - elbow[s]);
        P3 down = Turned(rest(side.hangs), {tail[0], tail[1], tail[2]});
        down = Unit(down - along[s] * Dot(down, along[s]));
        std::copy(down.begin(), down.end(), side.down);
        out0[s] = Cross(along[s], down);
    }
    // the drawn vertices: whatever hangs on the two joints, in one run
    std::uint32_t last = 0;
    std::uint32_t count = 0;
    mesh.firstVertex = static_cast<std::uint32_t>(model.vertices.size());
    const auto freeOf = [&](const SkinnedVertex& v, std::size_t s)
    {
        int sum = 0;
        for (int k = 0; k < 4; ++k)
        {
            sum += v.joints[k] == mesh.sides[s].hangs ? v.weights[k] : 0;
        }
        return static_cast<float>(sum) / 255.0f;
    };
    for (std::uint32_t i = 0; i < model.vertices.size(); ++i)
    {
        if (freeOf(model.vertices[i], 0) + freeOf(model.vertices[i], 1) > 0.0f)
        {
            mesh.firstVertex = std::min(mesh.firstVertex, i);
            last = i;
            ++count;
        }
    }
    if (count == 0 || last - mesh.firstVertex + 1 != count)
    {
        error = "the vertices of the sleeves are not one run";
        return false;
    }
    mesh.vertexCount = count;
    // the span along the arm, then how deep the bag is at each column
    float from[2] = {1.0e9f, 1.0e9f};
    float to[2] = {-1.0e9f, -1.0e9f};
    struct Spot
    {
        std::size_t side;
        float s, d, t;
    };
    std::vector<Spot> spots;
    for (std::uint32_t i = 0; i < count; ++i)
    {
        const SkinnedVertex& v = model.vertices[mesh.firstVertex + i];
        const std::size_t s = freeOf(v, 0) > 0.0f ? 0u : 1u;
        const P3 p = P3{v.position[0], v.position[1], v.position[2]} - elbow[s];
        const P3 down{mesh.sides[s].down[0], mesh.sides[s].down[1], mesh.sides[s].down[2]};
        spots.push_back({s, Dot(p, along[s]), Dot(p, down), Dot(p, out0[s])});
        from[s] = std::min(from[s], spots.back().s);
        to[s] = std::max(to[s], spots.back().s);
    }
    for (std::size_t s = 0; s < 2; ++s)
    {
        SleeveMesh::Side& side = mesh.sides[s];
        side.along = (to[s] - from[s]) / static_cast<float>(kColumns - 1);
        for (int c = 0; c < kColumns; ++c)
        {
            const std::size_t k = static_cast<std::size_t>(c);
            const float at = from[s] + side.along * static_cast<float>(c);
            side.top[k] = elbow[s] + along[s] * at;
            side.lower[k] = Smooth((at + kElbow) / (2.0f * kElbow));
            side.deep[k] = 0.03f;
            for (const Spot& spot : spots)
            {
                side.deep[k] = spot.side == s && std::fabs(spot.s - at) < side.along ? std::max(side.deep[k], spot.d) : side.deep[k];
            }
        }
        side.thick.fill(kLeast);
    }
    for (std::uint32_t i = 0; i < count; ++i)
    {
        const Spot& spot = spots[i];
        SleeveMesh::Side& side = mesh.sides[spot.side];
        SleeveBind bind;
        bind.side = static_cast<std::uint32_t>(spot.side);
        bind.column = std::clamp((spot.s - from[spot.side]) / side.along, 0.0f, static_cast<float>(kColumns - 1));
        const std::size_t c = std::min(static_cast<std::size_t>(bind.column), static_cast<std::size_t>(kColumns - 2));
        const float deep = side.deep[c] + (side.deep[c + 1] - side.deep[c]) * (bind.column - static_cast<float>(c));
        bind.row = std::clamp(spot.d / deep, 0.0f, 1.0f) * static_cast<float>(kRows - 1);
        bind.over = std::max(-spot.d, 0.0f);
        bind.off = spot.t;
        const SkinnedVertex& v = model.vertices[mesh.firstVertex + i];
        bind.free = freeOf(v, spot.side);
        const P3 n{v.normal[0], v.normal[1], v.normal[2]};
        bind.normal[0] = Dot(n, along[spot.side]);
        bind.normal[1] = Dot(n, {side.down[0], side.down[1], side.down[2]});
        bind.normal[2] = Dot(n, out0[spot.side]);
        mesh.binds.push_back(bind);
        const int row = static_cast<int>(bind.row + 0.5f);
        const int column = static_cast<int>(bind.column + 0.5f);
        for (int r = std::max(row - 1, 0); r <= std::min(row + 1, kRows - 1); ++r)
        {
            for (int k = std::max(column - 1, 0); k <= std::min(column + 1, kColumns - 1); ++k)
            {
                side.thick[At(r, k)] = std::max(side.thick[At(r, k)], std::fabs(spot.t));
            }
        }
    }
    // the trunk: what goes with the joints from the hips to the chest and those that hang from them, up to the limbs and the neck
    std::vector<char> trunk(model.joints.size(), 0);
    trunk[0] = 1;
    for (std::size_t j = 1; j < trunk.size(); ++j)
    {
        trunk[j] = trunk[static_cast<std::size_t>(std::max(model.joints[j].parent, 0))];
        for (const char* name : {"neck", "leftShoulder", "rightShoulder", "leftUpperArm", "rightUpperArm", "leftUpperLeg", "rightUpperLeg"})
        {
            trunk[j] = static_cast<int>(j) == FindJoint(model, name) ? 0 : trunk[j];
        }
    }
    for (const SkinSpring& spring : model.springs)
    {
        for (std::size_t k = 0; spring.name == "Hair" && k < spring.joints.size(); ++k)
        {
            const SkinSpringJoint& one = spring.joints[k];
            const std::size_t own = static_cast<std::size_t>(one.joint);
            const P3 b = Place(Inverse(model.joints[own].inverseBind), {one.tail[0], one.tail[1], one.tail[2]});
            if (b[1] >= mesh.sides[0].top[0][1])
            {
                continue;
            }
            SleeveMesh::Lock lock{{own}, {b[0], b[1], b[2]}, one.hitRadius};
            for (std::size_t j = own + 1; j < model.joints.size(); ++j) // a parent comes before its children
            {
                if (std::find(lock.joints.begin(), lock.joints.end(), static_cast<std::size_t>(model.joints[j].parent)) != lock.joints.end())
                {
                    lock.joints.push_back(j);
                }
            }
            mesh.locks.push_back(std::move(lock));
        }
    }
    for (std::size_t s = 0; s < 2; ++s)
    {
        std::vector<char> below(model.joints.size(), 0);
        std::set<std::array<int, 3>> grains;
        mesh.arm[s].assign(model.joints.size(), 0);
        for (std::size_t j = 0; j < model.joints.size(); ++j)
        {
            for (int k = static_cast<int>(j); k >= 0; k = model.joints[static_cast<std::size_t>(k)].parent)
            {
                mesh.arm[s][j] = k == mesh.sides[s].arm[0] ? 1 : mesh.arm[s][j];
                below[j] = k == mesh.sides[s].arm[1] ? 1 : below[j];
            }
        }
        for (std::uint32_t i = 0; i < model.vertices.size(); ++i)
        {
            const std::uint8_t joint = model.vertices[i].joints[0];
            const float* const p = model.vertices[i].position;
            if (below[joint] != 0 && joint != mesh.sides[s].hangs && grains.insert({static_cast<int>(p[0] / kGrain), static_cast<int>(p[1] / kGrain), static_cast<int>(p[2] / kGrain)}).second)
            {
                mesh.forearms[s].push_back(i);
            }
        }
    }
    const std::uint32_t cageEnd = model.cage.firstVertex + model.cage.rows * model.cage.columns;
    for (std::uint32_t i = 0; i < model.vertices.size(); ++i)
    {
        const SkinnedVertex& v = model.vertices[i];
        int held = 0;
        for (int k = 0; k < 4; ++k)
        {
            held += trunk[v.joints[k]] != 0 ? v.weights[k] : 0;
        }
        const bool sleeve = i >= mesh.firstVertex && i < mesh.firstVertex + count;
        const bool cage = i >= model.cage.firstVertex && i < cageEnd;
        if (held > 200 && !sleeve && !cage)
        {
            mesh.trunk.push_back(i);
        }
    }
    // what lies under the clothes at rest is left out: it is never the outside
    std::array<float, 30 * 24> outside{};
    const auto cell = [](const float* p)
    {
        const float turn = std::atan2(p[0], p[2]) / (2.0f * kPi) + 0.5f;
        return static_cast<std::size_t>(std::clamp(static_cast<int>(p[1] / 0.05f), 0, 29) * 24 + std::clamp(static_cast<int>(turn * 24.0f), 0, 23));
    };
    for (const std::uint32_t i : mesh.trunk)
    {
        const float* const p = model.vertices[i].position;
        outside[cell(p)] = std::max(outside[cell(p)], std::hypot(p[0], p[2]));
    }
    std::erase_if(mesh.trunk, [&](std::uint32_t i) { const float* const p = model.vertices[i].position; return std::hypot(p[0], p[2]) < outside[cell(p)] - kUnder; });
    std::vector<int> number(model.vertices.size(), -1);
    for (std::size_t i = 0; i < mesh.trunk.size(); ++i)
    {
        number[mesh.trunk[i]] = static_cast<int>(i);
    }
    for (std::size_t i = 0; i + 2 < model.indices.size(); i += 3)
    {
        for (std::size_t k = 0; k < 3; ++k)
        {
            const int a = number[model.indices[i + k]];
            const int b = number[model.indices[i + (k + 1) % 3]];
            if (a >= 0 && b >= 0)
            {
                mesh.edges.push_back({static_cast<std::uint32_t>(std::min(a, b)), static_cast<std::uint32_t>(std::max(a, b))});
            }
        }
    }
    std::sort(mesh.edges.begin(), mesh.edges.end());
    mesh.edges.erase(std::unique(mesh.edges.begin(), mesh.edges.end()), mesh.edges.end());
    out = std::move(mesh);
    return true;
}

float Sleeves::Reach(float y, float turn) const
{
    if (!std::isfinite(y + turn))
    {
        return 0.0f; // a number that is none has no place in the table, and std::clamp lets it through
    }
    const float row = std::clamp((y - kLow) / kHigh, 0.0f, static_cast<float>(kHeights - 1) - 0.001f);
    float column = turn / (2.0f * kPi) * static_cast<float>(kTurns);
    column -= std::floor(column / static_cast<float>(kTurns)) * static_cast<float>(kTurns);
    const int r = static_cast<int>(row);
    const int c = static_cast<int>(column) % kTurns;
    const float v = row - static_cast<float>(r);
    const float u = column - std::floor(column);
    const auto at = [&](int i, int k) { return m_body[static_cast<std::size_t>(i * kTurns + k % kTurns)]; };
    return (at(r, c) * (1 - u) + at(r, c + 1) * u) * (1 - v) + (at(r + 1, c) * (1 - u) + at(r + 1, c + 1) * u) * v;
}

// The table of the body: each vertex of the trunk and each point down the skirt pushes the four corners round it out to itself.
void Sleeves::Measure(const SleeveMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin, const std::vector<float>& skirt, std::size_t around)
{
    m_body.fill(0.0f);
    // height, turn and distance from the middle: along an edge these are drawn straight, which lies a little outside of the edge
    const auto round = [](const P3& p)
    {
        const P3 at{(p[1] - kLow) / kHigh, std::atan2(p[0], p[2]) / (2.0f * kPi) * static_cast<float>(kTurns) + static_cast<float>(kTurns), std::hypot(p[0], p[2])};
        return std::fabs(at[0]) + at[2] < 1000.0f ? at : P3{-10.0f, 0.0f, 0.0f}; // a number that is none lies under the table
    };
    const auto mark = [&](const P3& at)
    {
        const int row = static_cast<int>(std::floor(at[0]));
        const int turn = static_cast<int>(at[1]);
        for (int r = std::max(row, 0); r <= std::min(row + 1, kHeights - 1); ++r)
        {
            for (int k = turn; k <= turn + 1; ++k)
            {
                float& corner = m_body[static_cast<std::size_t>(r * kTurns + k % kTurns)];
                corner = std::max(corner, at[2]);
            }
        }
    };
    const auto line = [&](const P3& a, P3 b)
    {
        constexpr float half = 0.5f * static_cast<float>(kTurns);
        b[1] += b[1] - a[1] > half ? -2.0f * half : b[1] - a[1] < -half ? 2.0f * half : 0.0f;
        const int parts = 1 + static_cast<int>(std::max(std::fabs(b[0] - a[0]), std::fabs(b[1] - a[1])));
        for (int k = 1; k < parts; ++k)
        {
            mark(a + (b - a) * (static_cast<float>(k) / static_cast<float>(parts)));
        }
    };
    m_round.resize(mesh.trunk.size());
    for (std::size_t i = 0; i < mesh.trunk.size(); ++i)
    {
        P3 p;
        SkinPoint(model.vertices[mesh.trunk[i]], skin, p.data());
        m_round[i] = round(p);
        mark(m_round[i]);
    }
    for (const auto& [i, k] : mesh.edges)
    {
        line(m_round[i], m_round[k]);
    }
    m_round.clear();
    for (std::size_t i = 0; around > 0 && i < skirt.size() / 3; ++i)
    {
        m_round.push_back(round({skirt[3 * i], skirt[3 * i + 1], skirt[3 * i + 2]}));
        mark(m_round[i]);
        if (i >= around)
        {
            line(m_round[i - around], m_round[i]);
        }
    }
    // a corner no vertex came near takes the mean of the two beside it
    const Table seen = m_body;
    for (int r = 0; r < kHeights; ++r)
    {
        for (int c = 0; c < kTurns; ++c)
        {
            const auto beside = [&](int k) { return seen[static_cast<std::size_t>(r * kTurns + (c + k + kTurns) % kTurns)]; };
            m_body[static_cast<std::size_t>(r * kTurns + c)] = std::max(beside(0), 0.5f * (std::max(beside(-1), beside(-2)) + std::max(beside(1), beside(2))));
        }
    }
    m_widest = *std::max_element(m_body.begin(), m_body.end());
}

float Sleeves::Inside(const P3& p, float margin) const
{
    if (p[0] * p[0] + p[2] * p[2] > (m_widest + margin) * (m_widest + margin))
    {
        return 0.0f; // told before the angle is taken
    }
    const float need = Reach(p[1], std::atan2(p[0], p[2]));
    const bool over = p[1] > kLow + kHigh * static_cast<float>(kHeights - 1);
    return need <= 0.0f || over ? 0.0f : std::max(need + margin - std::hypot(p[0], p[2]), 0.0f);
}

void Sleeves::MakeRoom(const SleeveMesh& mesh, const SkinModel& model, std::vector<Affine>& skin, const std::vector<float>& skirt, std::size_t around)
{
    Measure(mesh, model, skin, skirt, around);
    for (std::size_t s = 0; s < 2; ++s)
    {
        const float own = mesh.sides[s].top[kColumns - 1][0] < 0.0f ? -1.0f : 1.0f;
        for (int k = 0; k < kTurnsOut; ++k) // the outside of the body is round: a turn finds it a little farther out
        {
            float most = 0.0f;
            P3 way{};
            P3 hand{};
            float sum = 0.0f;
            for (const std::uint32_t i : mesh.forearms[s])
            {
                P3 p;
                SkinPoint(model.vertices[i], skin, p.data());
                const float in = Inside(p, kLeast);
                most = std::max(most, in);
                // a hand on its way from the back to the front goes round by its own side, and not through the body and out by the other
                const float round = Smooth((in - kLeast) / kRound - 1.0f);
                way = way + (Unit({p[0], 0.0f, p[2]}) * (1.0f - round) + P3{own, 0.0f, 0.0f} * round) * in;
                hand = hand + p * in;
                sum += in;
            }
            if (sum <= 0.0f)
            {
                break;
            }
            // the turn about the shoulder that takes the place it is deepest at out by that much
            const std::size_t upper = static_cast<std::size_t>(mesh.sides[s].arm[0]);
            const P3 shoulder = Place(skin[upper], Origin(Inverse(model.joints[upper].inverseBind)));
            const P3 arm = hand * (1.0f / sum) - shoulder;
            const P3 axis = Cross(arm, Unit(way));
            const float lever = Length(axis);
            if (lever < 0.05f)
            {
                break;
            }
            const Affine turn = Turn(axis * (1.0f / lever), std::min(most, kHandMost) / lever, shoulder);
            for (std::size_t j = 0; j < skin.size(); ++j)
            {
                skin[j] = mesh.arm[s][j] != 0 ? Compose(skin[j], turn) : skin[j];
            }
        }
    }
}

void Sleeves::KeepOut(const SleeveMesh::Side& side, P3& p, P3& before, int point) const
{
    const float out = std::hypot(p[0], p[2]);
    const float in = Inside(p, side.thick[static_cast<std::size_t>(point)] + kLeast);
    if (in > 0.0f && out > 1.0e-4f)
    {
        const float move = std::min(in, kOutMost) / out;
        const P3 pushed{p[0] + p[0] * move, p[1], p[2] + p[2] * move};
        before = before + (pushed - p) + (p - before) * kRubs; // moved out, it has gained no speed; and the cloth rubs on cloth
        p = pushed;
    }
}

void Sleeves::LayHair(const SleeveMesh& mesh, const SkinModel& model, std::vector<Affine>& skin, float dt)
{
    const bool fresh = m_aside.size() != mesh.locks.size();
    m_aside.resize(mesh.locks.size(), P3{0.0f, 0.0f, 0.0f});
    for (std::size_t k = 0; k < mesh.locks.size(); ++k)
    {
        const SleeveMesh::Lock& lock = mesh.locks[k];
        const std::size_t own = lock.joints.front();
        const P3 from = Place(skin[own], Origin(Inverse(model.joints[own].inverseBind)));
        const P3 end = Place(skin[own], {lock.to[0], lock.to[1], lock.to[2]});
        const P3 out = Unit({end[0], 0.0f, end[2]}, {0.0f, 0.0f, -1.0f});
        float most = 0.0f;
        for (std::size_t s = 0; s < 2; ++s)
        {
            for (std::size_t i = 0; i < static_cast<std::size_t>(kPoints); ++i)
            {
                const P3 way = m_now[s][i] - end;
                const float farther = Dot(way, out);
                const float in = farther + mesh.sides[s].thick[i] + lock.radius;
                if (in > most)
                {
                    const float beside = Length(way - out * farther);
                    most = std::max(most, in * (1.0f - Smooth((beside - kBeside) / kBeside)) * (1.0f - Smooth((farther - kOver) / kOver)));
                }
            }
        }
        const P3 to = out * most;
        m_aside[k] = fresh || !(dt >= 0.0f) ? to : m_aside[k] + (to - m_aside[k]) * (1.0f - std::exp(-dt / kLays));
        const P3 arm = end - from;
        const P3 axis = Cross(arm, end + m_aside[k] - from);
        const float size = Length(axis);
        if (size > 1.0e-7f)
        {
            const Affine turn = Turn(axis * (1.0f / size), std::atan2(size, Dot(arm, arm + m_aside[k])), from);
            for (const std::size_t j : lock.joints)
            {
                skin[j] = Compose(skin[j], turn);
            }
        }
    }
}

void Sleeves::Step(const SleeveMesh& mesh, const std::array<Points, 2>& held, const float down[3], const float wind[3], float drag)
{
    for (std::size_t s = 0; s < 2; ++s)
    {
        for (int c = 0; c < kColumns; ++c)
        {
            m_before[s][At(0, c)] = m_now[s][At(0, c)] = held[s][At(0, c)];
        }
        for (std::size_t i = kColumns; i < static_cast<std::size_t>(kPoints); ++i)
        {
            P3& p = m_now[s][i];
            const P3 blown = P3{wind[0], wind[1], wind[2]} * (kStep * kCatches);
            P3 way = p - m_before[s][i];
            way = way * std::min(1.0f, kFast / std::max(Length(way), 1.0e-6f));
            const P3 pull = P3{down[0], down[1], down[2]} * kGravity + (held[s][i] - p) * kShape;
            m_before[s][i] = p;
            p = p + way + (blown - way) * drag + pull * (kStep * kStep);
        }
    }
    for (int round = 0; round < kRounds; ++round)
    {
        for (std::size_t s = 0; s < 2; ++s)
        {
            const SleeveMesh::Side& side = mesh.sides[s];
            Points& p = m_now[s];
            for (int r = 1; r < kRows; ++r)
            {
                for (int turn = 0; turn < kColumns; ++turn)
                {
                    const int c = round % 2 == 0 ? turn : kColumns - 1 - turn; // to and fro, or the cloth would drift to one side
                    const float link = side.deep[static_cast<std::size_t>(c)] / static_cast<float>(kRows - 1);
                    Keep(p[At(r - 1, c)], p[At(r, c)], r == 1, link, link);
                    if (r > 1)
                    {
                        Keep(p[At(r - 2, c)], p[At(r, c)], r == 2, 2.0f * link * kBends, 2.0f * link, 0.5f);
                    }
                    if (c == 0)
                    {
                        continue;
                    }
                    // the lower edge runs aslant where the bag grows deeper
                    const float drop = (side.deep[static_cast<std::size_t>(c)] - side.deep[static_cast<std::size_t>(c - 1)]) / static_cast<float>(kRows - 1);
                    const float level = std::hypot(side.along, drop * static_cast<float>(r));
                    const float falls = std::hypot(side.along, link + drop * static_cast<float>(r - 1));
                    const float rises = std::hypot(side.along, link - drop * static_cast<float>(r));
                    Keep(p[At(r, c - 1)], p[At(r, c)], false, level * kGathers, level);
                    Keep(p[At(r - 1, c - 1)], p[At(r, c)], r == 1, falls * kSkews, falls * 1.04f);
                    Keep(p[At(r - 1, c)], p[At(r, c - 1)], r == 1, rises * kSkews, rises * 1.04f);
                }
            }
            for (int r = 1; r < kRows; ++r)
            {
                for (int turn = 0; turn < kColumns; ++turn)
                {
                    const int c = round % 2 == 0 ? turn : kColumns - 1 - turn; // to and fro, or the cloth would drift to one side
                    if (c > 0 && c + 1 < kColumns)
                    {
                        Straighten(p[At(r, c - 1)], p[At(r, c)], p[At(r, c + 1)], false, kStiff);
                    }
                    if (r + 1 < kRows)
                    {
                        Straighten(p[At(r - 1, c)], p[At(r, c)], p[At(r + 1, c)], r == 1, kStiff);
                    }
                }
            }
            for (int i = kColumns; i < kPoints; ++i)
            {
                KeepOut(side, p[static_cast<std::size_t>(i)], m_before[s][static_cast<std::size_t>(i)], i);
            }
        }
    }
    for (std::size_t i = kColumns; i < static_cast<std::size_t>(kPoints); ++i)
    {
        for (std::size_t k = kColumns; k < static_cast<std::size_t>(kPoints); ++k)
        {
            const P3 way = m_now[1][k] - m_now[0][i];
            if (Dot(way, way) < kApart * kApart) // told before the root is taken: nearly all are far apart
            {
                Keep(m_now[0][i], m_now[1][k], false, kApart, kFar, 0.5f);
            }
        }
    }
}

void Sleeves::Dress(const SleeveMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin)
{
    m_drawn.resize(8 * mesh.binds.size());
    const std::array<Wide, 2> wide{Widened(m_now[0]), Widened(m_now[1])};
    for (std::size_t i = 0; i < mesh.binds.size(); ++i)
    {
        const SleeveBind& b = mesh.binds[i];
        const SleeveMesh::Side& side = mesh.sides[b.side];
        P3 p;
        P3 along;
        P3 down;
        Surface(wide[b.side], b.column, b.row, p, along, down);
        along = Unit(along);
        down = Unit(down - along * Dot(down, along));
        const P3 out = Cross(along, down);
        p = p - down * b.over + out * b.off;
        P3 normal = along * b.normal[0] + down * b.normal[1] + out * b.normal[2];
        if (b.free < 1.0f)
        {
            // the joints' part of it, the one the sleeve hangs on left out
            const SkinnedVertex& v = model.vertices[mesh.firstVertex + i];
            P3 joints{};
            P3 turned{};
            float sum = 0.0f;
            for (int k = 0; k < 4; ++k)
            {
                if (v.weights[k] != 0 && v.joints[k] != side.hangs)
                {
                    const float share = static_cast<float>(v.weights[k]);
                    joints = joints + Place(skin[v.joints[k]], {v.position[0], v.position[1], v.position[2]}) * share;
                    turned = turned + Turned(skin[v.joints[k]], {v.normal[0], v.normal[1], v.normal[2]}) * share;
                    sum += share;
                }
            }
            if (sum > 0.0f)
            {
                p = joints * ((1.0f - b.free) / sum) + p * b.free;
                normal = turned * ((1.0f - b.free) / sum) + normal * b.free;
            }
        }
        // round an arm that lies on the body the bag is pressed flat on that side, wholly from where half of it is the sheet's
        const float in = Inside(p, 0.5f * kLeast) * std::min(2.0f * b.free, 1.0f);
        p = p + Unit({p[0], 0.0f, p[2]}, {}) * in;
        normal = Unit(normal);
        const float v[8] = {p[0], p[1], p[2], 1.0f, normal[0], normal[1], normal[2], 0.0f};
        std::copy_n(v, 8, &m_drawn[8 * i]);
    }
}

void Sleeves::Update(const SleeveMesh& mesh, const SkinModel& model, const std::vector<Affine>& skin, const Affine& world, const float wind[3], float dt, bool spread)
{
    std::array<Points, 2> held;
    for (std::size_t s = 0; s < 2; ++s)
    {
        Held(mesh.sides[s], skin, held[s]);
    }
    const Affine back = Inverse(world);
    const P3 down = Turned(back, {0.0f, -1.0f, 0.0f});
    const P3 air = Turned(back, {wind[0], wind[1], wind[2]});
    if (!m_ready || !(Length(Origin(world) - Origin(m_world)) < kJump) || !Sound(m_now))
    {
        m_now = m_before = m_held = held;
        m_aside.clear();
        m_leftover = 0.0f;
        m_settles = kSettles;
        m_ready = true;
    }
    if (m_settles > 0)
    {
        for (int k = spread ? std::min(kSettlesACall, m_settles) : m_settles; k > 0; --k, --m_settles)
        {
            Step(mesh, held, down.data(), air.data(), kSettleDrag);
        }
        m_before = m_settles == 0 ? m_now : m_before;
    }
    else if (dt > 0.0f)
    {
        // the cloth stays where it is in the world while the figure goes on
        const Affine moved = Compose(m_world, back);
        for (std::size_t s = 0; s < 2; ++s)
        {
            for (std::size_t i = 0; i < static_cast<std::size_t>(kPoints); ++i)
            {
                m_now[s][i] = Place(moved, m_now[s][i]);
                m_before[s][i] = Place(moved, m_before[s][i]);
                m_held[s][i] = Place(moved, m_held[s][i]);
            }
        }
        m_leftover = std::min(m_leftover + dt, kStep * static_cast<float>(kMostSteps));
        const int steps = static_cast<int>(m_leftover / kStep);
        for (int k = 1; k <= steps; ++k)
        {
            // the arm on its way from the last frame's place to this one's
            std::array<Points, 2> between;
            const float t = static_cast<float>(k) / static_cast<float>(steps);
            for (std::size_t s = 0; s < 2; ++s)
            {
                for (std::size_t i = 0; i < static_cast<std::size_t>(kPoints); ++i)
                {
                    between[s][i] = m_held[s][i] * (1.0f - t) + held[s][i] * t;
                }
            }
            Step(mesh, between, down.data(), air.data(), kDrag);
        }
        m_leftover -= static_cast<float>(steps) * kStep;
        for (std::size_t s = 0; s < 2 && steps == 0; ++s)
        {
            std::copy_n(held[s].begin(), kColumns, m_now[s].begin()); // the arm itself is never behind
        }
    }
    m_held = held;
    m_world = world;
    if (m_settles == 0)
    {
        Dress(mesh, model, skin);
    }
}

std::uint32_t JoinCloth(const SkirtMesh& skirtMesh, const Skirt& skirt, const SleeveMesh& sleeveMesh, const Sleeves& sleeves, std::vector<float>& out)
{
    const bool both = skirtMesh.vertexCount > 0;
    const std::uint32_t first = both ? std::min(sleeveMesh.firstVertex, skirtMesh.firstVertex) : sleeveMesh.firstVertex;
    const std::uint32_t end = std::max(sleeveMesh.firstVertex + sleeveMesh.vertexCount, both ? skirtMesh.firstVertex + skirtMesh.vertexCount : 0u);
    out.assign(8 * static_cast<std::size_t>(end - first), 0.0f);
    const auto put = [&](std::uint32_t from, const std::vector<float>& drawn) { std::copy(drawn.begin(), drawn.end(), out.begin() + 8 * static_cast<std::ptrdiff_t>(from - first)); };
    put(sleeveMesh.firstVertex, sleeves.Drawn());
    if (both)
    {
        put(skirtMesh.firstVertex, skirt.Drawn());
    }
    return first;
}

} // namespace dl
