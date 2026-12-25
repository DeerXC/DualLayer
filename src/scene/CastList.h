// CastList.h - who of the people has a model (docs/DESIGN.md 9, 12.2), from data/cast.tsv, and one person as placed in a frame.
// Rows:    three columns split by tabs: the name of a figure as the talks, the stands and the scenes use it (suzu, crowd_a), its
//          cooked model (.dls; its clips are the .dla beside it), and how much the face shows (quiet, open). A line that starts with # is a comment.
// Without: a person with no row, or whose file is not there, is drawn as the coloured placeholder, so the models can come one by
//          one and a fresh clone runs without any.
// Plain C++, no Windows: tested without a window (tests/test_cast.cpp).
#pragma once

#include "scene/Stands.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>

namespace dl::cast
{

struct Member
{
    std::string name;
    std::string file;
    bool open = false; ///< their face shows everything (scene/Talk.h ExpressionOf)
    std::string glad = {};  ///< the expression of the model they wear before the stage, empty: none; and how much of it
    float gladness = 0.0f; ///< 0 .. 1
};

/// The rows of data/cast.tsv. On a fault: false, `error` names the line, and `out` is empty.
inline bool Parse(const std::string& table, std::vector<Member>& out, std::string& error)
{
    out.clear();
    const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
    {
        const bool glad = cells.size() == 5;
        if ((cells.size() != 3 && !glad) || (cells[2] != "quiet" && cells[2] != "open") || cells[0].empty() || cells[1].size() < 5 || cells[1].substr(cells[1].size() - 4) != ".dls")
        {
            return tsv::Fail(error, number, "a row is a name, a .dls file, and quiet or open");
        }
        float gladness = 0.0f;
        if (glad && (cells[3].empty() || !tsv::Numbers(cells[4], 1, &gladness) || !(gladness > 0.0f) || gladness > 1.0f))
        {
            return tsv::Fail(error, number, "before the stage: an expression of the model and how much of it, over 0 to 1");
        }
        for (const Member& m : out)
        {
            if (m.name == cells[0])
            {
                return tsv::Fail(error, number, cells[0] + " has a row already");
            }
        }
        out.push_back({cells[0], cells[1], cells[2] == "open", glad ? cells[3] : std::string{}, gladness});
        return true;
    });
    if (!ok)
    {
        out.clear();
    }
    return ok;
}

/// A person in this frame.
struct Placed
{
    std::string name;
    Vec3 feet{};
    float yaw = 0.0f;      ///< UNITS: radians: the body
    float headTurn = 0.0f; ///< UNITS: radians: the head over it, positive to the right
    bool looks = false;    ///< at Nagi's eyes, as far as the head turns to her
    unsigned states = 0;   ///< the prop states they are there in
    stand::Idle idle = stand::Idle::Stand;
    bool reads = false; ///< looks down at the photo that Nagi holds out, in place of her eyes
    std::string scene = {}; ///< a scene keyed for its figures (embrace): <scene>_in once, then <scene> round and round; none of them: the idle
    bool glad = false;      ///< one of those who watch her sing (WatchStage): Member::glad on the face, unless a line of theirs is said
    bool calm = false;      ///< one of those who listen: a little of `relaxed` (CalmOf), unless `glad` is set too
    bool watches = false;   ///< looks at `watched` in place of Nagi's eyes
    Vec3 watched{};
    // app/Cast.cpp sets these two from where the others stand:
    bool listens = false; ///< to the singer (HeardBy)
    bool attends = false; ///< to Nagi, who stands before them: no small act begins
};

/// Those the data have watching (stand::Idle::Watch) are glad, and look at Suzu as she sings; whom Nagi comes close to turns to
/// Nagi, by the same distances as everywhere (stand::HeadTurn). `singer`: the feet of Suzu on the stage, `her`: Nagi's.
inline void WatchStage(Placed& p, const Vec3& singer, const Vec3& her, float herEyes)
{
    const float metres = std::hypot(singer.x - p.feet.x, singer.z - p.feet.z);
    const bool listens = p.idle == stand::Idle::Listen;
    if ((p.idle != stand::Idle::Watch && !listens) || metres < 0.5f)
    {
        return;
    }
    p.glad = !listens;
    p.calm = listens;
    constexpr float kMost = 0.7854f;
    const float close = std::clamp((4.5f - std::hypot(her.x - p.feet.x, her.z - p.feet.z)) / 2.0f, 0.0f, 1.0f);
    const float turned = listens ? 0.0f : close * close * (3.0f - 2.0f * close);
    const float way = std::remainder(std::atan2(singer.x - p.feet.x, singer.z - p.feet.z) - p.yaw, 6.2831853f);
    if (std::fabs(way) > 1.75f)
    {
        return; // the back to the stage: they look where they look
    }
    p.watches = true;
    p.headTurn += (1.0f - turned) * std::clamp(way, -kMost, kMost);
    const float eyes = singer.y + 1.45f;
    p.watched = {singer.x + turned * (her.x - singer.x), eyes + turned * (herEyes - eyes), singer.z + turned * (her.z - singer.z)};
}

/// UNITS: metres: how tall the placeholder of a person is: a child, someone low, anyone else.
inline float PlaceholderHeight(const Placed& p)
{
    const bool low = p.idle == stand::Idle::Sit || p.idle == stand::Idle::Crouch;
    return p.name == "sora" ? 1.25f : low ? 1.15f : 1.65f;
}

/// The loop that shows an idle, `talks`: while a line of theirs is said. A model without it shows the one without the talk,
/// then `stand`, then its first loop that is called idle.. (app/Cast.cpp ClipFor).
inline const char* ClipOf(stand::Idle idle, bool talks)
{
    switch (idle)
    {
    case stand::Idle::Talk:
        return "talk";
    case stand::Idle::Sit:
        return talks ? "sit_talk" : "sit";
    case stand::Idle::Crouch:
        return "crouch";
    case stand::Idle::Watch:
        return talks ? "talk" : "watch";
    default:
        return talks ? "talk" : "stand";
    }
}

/// A number from a name, the same in every run (FNV-1a).
inline std::uint32_t HashOf(const std::string& name)
{
    std::uint32_t h = 2166136261u;
    for (const char c : name)
    {
        h = (h ^ static_cast<unsigned char>(c)) * 16777619u;
    }
    return h;
}

/// 0 .. 1: where in its loops a person starts, the same each time for the same name, so that no two who stand together breathe as one.
inline float PhaseOf(const std::string& name)
{
    return static_cast<float>(HashOf(name) % 997u) / 997.0f;
}

/// When a person does one of their small acts (a look aside, a hand to the sleeve) in place of the loop, and which: asked at the end
/// of every round of the loop. An act comes after one round, now and then after two, never the same one twice running.
/// WHY rounds and no seconds: an act leaves the loop at its first pose and comes back to it there, so nothing has to be blended.
/// WHY seeded by the name: two people never keep the same time, and a played run (app/Script.h) shows the same acts again.
class ActClock
{
  public:
    ActClock() = default;
    explicit ActClock(const std::string& name) : m_state(HashOf(name)) {}

    /// 0: the loop again; 1 .. `acts`: that act now.
    int Next(int acts)
    {
        const std::uint32_t drawn = Draw();
        if (acts <= 0 || (!m_waited && drawn % 4u == 0u))
        {
            m_waited = true;
            return 0;
        }
        m_waited = false;
        if (acts == 1 || m_last == 0)
        {
            m_last = 1 + static_cast<int>(Draw() % static_cast<std::uint32_t>(acts));
        }
        else // one of the others: those from the last one on are counted one lower
        {
            const int other = 1 + static_cast<int>(Draw() % static_cast<std::uint32_t>(acts - 1));
            m_last = other < m_last ? other : other + 1;
        }
        return m_last;
    }

  private:
    std::uint32_t Draw()
    {
        m_state = m_state * 1664525u + 1013904223u; // a linear congruential generator; its high bits are the random ones
        return m_state >> 16;
    }
    std::uint32_t m_state = 1u;
    int m_last = 0;
    bool m_waited = false; ///< a round has passed since the last act
};

/// Who `p` listens to among `people`, nullptr: nobody. It is Suzu, in the same moment, up to 8 m away and before them.
inline const Placed* HeardBy(const Placed& p, const std::vector<Placed>& people)
{
    constexpr float kHeard = 8.0f; // UNITS: metres
    constexpr float kBefore = 0.5f; // the cosine of 60 degrees to either side
    if (p.idle != stand::Idle::Stand)
    {
        return nullptr;
    }
    for (const Placed& singer : people)
    {
        const float x = singer.feet.x - p.feet.x;
        const float z = singer.feet.z - p.feet.z;
        const float away = std::hypot(x, z);
        if (singer.name == "suzu" && p.name != "suzu" && (singer.states & p.states) != 0 && away < kHeard && std::fabs(singer.feet.y - p.feet.y) < 2.0f &&
            x * std::sin(p.yaw) + z * std::cos(p.yaw) > kBefore * away)
        {
            return &singer;
        }
    }
    return nullptr;
}

/// How much of the expression `relaxed` one who listens wears: a quarter to a half, the same each time for the same name.
inline float CalmOf(const std::string& name)
{
    return 0.25f + 0.25f * PhaseOf(name);
}

/// How much of a person who stands at `feet` is drawn while the camera at `eye` follows Nagi, whose head is at `her`: kGhost for one
/// in the way, whose body the line between the two goes through or who has the camera in it, else 1.
/// WHY not the camera pulled in as before a wall: it would jump at everybody she walks past.
inline constexpr float kGhost = 0.2f;
inline float SeenShare(const Vec3& eye, const Vec3& her, const Vec3& feet)
{
    constexpr float kBody = 0.38f;   // UNITS: metres round the middle: shoulders and sleeves
    constexpr float kTall = 1.85f;   // UNITS: metres
    constexpr float kBeside = 0.45f; // UNITS: metres: who is this near to her stands with her and hides little
    const float x = her.x - eye.x;
    const float z = her.z - eye.z;
    const float length = std::hypot(x, z);
    if (length < 0.01f)
    {
        return 1.0f;
    }
    // the place on the line nearest to the person, seen from above, in metres from the eye
    const float along = std::clamp(((feet.x - eye.x) * x + (feet.z - eye.z) * z) / length, 0.0f, length);
    const float across = std::hypot(eye.x + x * along / length - feet.x, eye.z + z * along / length - feet.z);
    const float height = eye.y + (her.y - eye.y) * along / length;
    const bool between = along < length - kBeside && across < kBody && height > feet.y && height < feet.y + kTall;
    return between ? kGhost : 1.0f;
}

/// Where a scene stands `seconds` after its start: the move that leads in, of `moveSeconds`, then the loop, of `loopSeconds`.
struct SceneAt
{
    bool in = false;     ///< the move is still played
    float seconds = 0.0f; ///< of the move, or of the loop
};
inline SceneAt SceneTime(float seconds, float moveSeconds, float loopSeconds)
{
    if (seconds < moveSeconds)
    {
        return {true, std::max(0.0f, seconds)};
    }
    return {false, loopSeconds > 0.0f ? std::fmod(seconds - moveSeconds, loopSeconds) : 0.0f};
}

} // namespace dl::cast
