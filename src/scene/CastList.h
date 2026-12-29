// CastList.h - who of the people has a model (docs/DESIGN.md 9, 12.2), from data/cast.tsv, one person as placed in a frame,
//              who keeps whom company, from data/company.tsv, and who wears what where, from data/outfits.tsv.
// Rows:    three columns split by tabs: the name of a figure as the talks, the stands and the scenes use it (suzu, crowd_a), its
//          cooked model (.dls; its clips are the .dla beside it), and how much the face shows (quiet, open). A line that starts with # is a comment.
// Without: a person with no row, or whose file is not there, is drawn as the coloured placeholder, so the models can come one by
//          one and a fresh clone runs without any.
// Plain C++, no Windows: tested without a window (tests/test_cast.cpp).
#pragma once

#include "scene/SceneData.h"
#include "scene/Scenery.h"
#include "scene/Stands.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <sstream>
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
    std::string name; ///< the person: who speaks, sings and has company, whatever they wear
    Vec3 feet{};
    float yaw = 0.0f;      ///< UNITS: radians: the body
    float headTurn = 0.0f; ///< UNITS: radians: the head over it, positive to the right
    bool looks = false;    ///< at Nagi's eyes, as far as the head turns to her
    unsigned states = 0;   ///< the prop states they are there in
    stand::Idle idle = stand::Idle::Stand;
    bool reads = false; ///< looks down at the photo that Nagi holds out, in place of her eyes
    std::string scene = {}; ///< a scene keyed for its figures (embrace): <scene>_in once, then <scene> round and round; none of them: the idle
    bool glad = false; ///< one of those who watch her sing (WatchStage): Member::glad on the face, unless a line of theirs is said
    bool calm = false; ///< one of those who listen: a little of `relaxed` (CalmOf), unless `glad` is set too
    // on a round (scene/Rounds.h)
    std::string does = {};    ///< the loop they play, in place of that of the idle; "": they are on no round
    std::string carries = {}; ///< a thing of data/held.tsv in their hands
    std::string lies = {};    ///< a thing of theirs that is on the ground, or on its way there
    Vec3 lain{};              ///< where they stood when they laid it down, and their yaw
    float lainYaw = 0.0f;
    float laid = 0.0f;        ///< 0 in the hands .. 1 on the ground
    float left = -1.0f;       ///< UNITS: metres to the next place while they walk; under 0: they stand
    // on a boat that the surge of the opening lifts (scene/TownTypes.h Afloat): the middle of its waterline
    bool rides = false;
    float boatX = 0.0f;
    float boatZ = 0.0f;
    bool greets = false;   ///< a day like any other: they greet Nagi as she comes near (app/CastPlay.h), as nobody does in the storm
    bool startled = false; ///< the surge has their eyes, no longer Nagi or the singer; it shows on the face
    Vec3 air{};             ///< UNITS: m/s: the wind where they stand (render/Breeze.h); none under a roof and in a photo
    std::string wears = {}; ///< the row of data/cast.tsv whose model they are here (FigureAt); "": that of their name
};

/// Those the data have watching (stand::Idle::Watch) are glad, those who listen are calm.
/// `singer`: the feet of Suzu on the stage. Where they look is Cast's (HeardBy).
inline void WatchStage(Placed& p, const Vec3& singer)
{
    if (std::hypot(singer.x - p.feet.x, singer.z - p.feet.z) < 0.5f)
    {
        return; // Suzu herself
    }
    p.glad = p.idle == stand::Idle::Watch && !p.startled;
    p.calm = p.idle == stand::Idle::Listen && !p.startled;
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
    default: // who watches or listens stands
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

/// UNITS: seconds from the end of one small act to the next, at least and at most.
struct Rest
{
    float least = 5.0f;
    float most = 9.0f;
};

/// When a person does one of their small acts (a look aside, a hand to the sleeve), and which: never the same one twice running.
/// WHY seeded by the name: two people never keep the same time, and a played run (app/Script.h) shows the same acts again.
class ActClock
{
  public:
    ActClock() = default;
    explicit ActClock(const std::string& name) : m_state(HashOf(name)) {}

    /// Moves on by `dt` in which nothing is done; true when it is time for an act. The first comes sooner, somewhere within `rest.most`.
    bool Due(float dt, const Rest& rest)
    {
        if (m_left < 0.0f)
        {
            const float least = m_begun ? rest.least : 0.0f;
            m_left = least + (rest.most - least) * static_cast<float>(Draw() % 1000u) / 1000.0f;
            m_begun = true;
        }
        m_left -= dt;
        return m_left < 0.0f;
    }

    /// Which of `acts` acts: 1 .. `acts`.
    int Next(int acts)
    {
        const bool other = m_last > 0 && m_last <= acts && acts > 1;
        const int drawn = 1 + static_cast<int>(Draw() % static_cast<std::uint32_t>(other ? acts - 1 : acts));
        m_last = other && drawn >= m_last ? drawn + 1 : drawn; // one of the others: from the last one on they are counted one lower
        return m_last;
    }

  private:
    std::uint32_t Draw()
    {
        m_state = m_state * 1664525u + 1013904223u; // a linear congruential generator; its high bits are the random ones
        return m_state >> 16;
    }
    std::uint32_t m_state = 1u;
    float m_left = -1.0f; ///< UNITS: seconds to the next act; below 0: not drawn yet
    bool m_begun = false;
    int m_last = 0;
};

/// A row of data/company.tsv: two who stand together, or one alone with a pace of their own.
struct Company
{
    unsigned states = 0; ///< the prop states of the moment
    std::string one;
    std::string other; ///< "": nobody
    Rest rest;
};

/// The rows of data/company.tsv. On a fault: false, `error` names the line, and `out` is empty.
inline bool ParseCompany(const std::string& table, std::vector<Company>& out, std::string& error)
{
    out.clear();
    const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
    {
        Company row;
        day::Moment moment = day::Moment::Noon;
        std::istringstream rest(cells.size() == 4 ? cells[3] : "");
        const bool opening = cells[0] == "opening";
        if (cells.size() != 4 || cells[1].empty() || cells[1] == cells[2] || (!opening && !day::MomentOf(cells[0], moment)) ||
            !(rest >> row.rest.least >> row.rest.most) || row.rest.least < 0.0f || row.rest.most <= row.rest.least)
        {
            return tsv::Fail(error, number, "a row is opening, night, noon or evening, a person, the one with them or nothing, and two seconds, the lesser first");
        }
        row.states = opening ? scene::kFestival : 1u << scene::SceneryOf(moment).state;
        row.one = cells[1];
        row.other = cells[2];
        for (const Company& r : out)
        {
            for (const std::string& name : {row.one, row.other})
            {
                if (r.states == row.states && !name.empty() && (name == r.one || name == r.other))
                {
                    return tsv::Fail(error, number, name + " has a row of that moment already");
                }
            }
        }
        out.push_back(row);
        return true;
    });
    if (!ok)
    {
        out.clear();
    }
    return ok;
}

/// The row of `p`, nullptr: they have none.
inline const Company* CompanyOf(const std::vector<Company>& rows, const Placed& p)
{
    const auto at = std::find_if(rows.begin(), rows.end(), [&](const Company& r) { return (r.states & p.states) != 0 && (r.one == p.name || r.other == p.name); });
    return at != rows.end() ? &*at : nullptr;
}

/// Which clothes a person wears at one place.
struct Outfit
{
    std::string person;
    std::string place;  ///< night, noon, evening, opening or ending
    std::string which;  ///< the last cell of the stand, `!` and all, or the group of the figure
    std::string figure; ///< the row of data/cast.tsv
};

/// The rows of data/outfits.tsv, every figure one of `members`. On a fault: false, `error` names the line, and `out` is empty.
inline bool ParseOutfits(const std::string& table, const std::vector<Member>& members, std::vector<Outfit>& out, std::string& error)
{
    out.clear();
    const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
    {
        day::Moment moment = day::Moment::Noon;
        if (cells.size() != 4 || cells[0].empty() || (cells[1] != "opening" && cells[1] != "ending" && !day::MomentOf(cells[1], moment)))
        {
            return tsv::Fail(error, number, "a row is a person, a moment, opening or ending, which row there, and a figure");
        }
        if (std::none_of(members.begin(), members.end(), [&](const Member& m) { return m.name == cells[3]; }))
        {
            return tsv::Fail(error, number, cells[3] + " has no row in data/cast.tsv");
        }
        if (std::any_of(out.begin(), out.end(), [&](const Outfit& o) { return o.person == cells[0] && o.place == cells[1] && o.which == cells[2]; }))
        {
            return tsv::Fail(error, number, cells[0] + " has a row for that place already");
        }
        out.push_back({cells[0], cells[1], cells[2], cells[3]});
        return true;
    });
    if (!ok)
    {
        out.clear();
    }
    return ok;
}

/// The figure `person` is at a place: of the row for it, else of their own name.
inline std::string FigureAt(const std::vector<Outfit>& rows, const std::string& person, const std::string& place, const std::string& which)
{
    const auto at = std::find_if(rows.begin(), rows.end(), [&](const Outfit& o) { return o.person == person && o.place == place && o.which == which; });
    return at != rows.end() ? at->figure : person;
}

/// The figures of `rows` that are not there although other clothes of the same person are; `has` tells whether a figure is. The person then
/// goes in those everywhere, and nothing in the picture says so. Somebody with no figure at all is the placeholder, and no fault.
template <typename Has>
std::vector<std::string> LostClothes(const std::vector<Outfit>& rows, Has has)
{
    std::vector<std::string> lost;
    for (const Outfit& o : rows)
    {
        const bool other = std::any_of(rows.begin(), rows.end(), [&](const Outfit& r) { return r.person == o.person && has(r.figure); });
        if (other && !has(o.figure) && std::find(lost.begin(), lost.end(), o.figure) == lost.end())
        {
            lost.push_back(o.figure);
        }
    }
    return lost;
}

/// Whether clothes in the video memory leave it now: nobody wears them, other clothes of the same person are there, and no photo has asked for
/// them in the last kPhotoKeeps frames. WHY the wait: after a change several photos are drawn, one a frame, and the same clothes went up and
/// down again for each of them, 4 to 13 ms a time.
inline constexpr int kPhotoKeeps = 60; ///< UNITS: frames. All the photos are fewer
inline bool ClothesLeave(bool worn, bool others, int sincePhoto)
{
    return !worn && others && sincePhoto > kPhotoKeeps;
}

/// Where a seat of a model was in the last frame; `used` false: it has never been shown.
struct SeatPlace
{
    Vec3 feet{};
    bool used = false;
};

/// Which of the `seats` of one model each of its `people` takes, -1: none is left. Whoever stands within `step` of a used seat is
/// the one of the last frame and keeps it; only then the others take the nearest of those that are free.
/// WHY in this order: in a ripple the figures of two moments come in one list, and the new one took the seat of the one on the screen.
inline std::vector<int> SeatsOf(const std::vector<SeatPlace>& seats, const std::vector<Vec3>& people, float step)
{
    std::vector<int> out(people.size(), -1);
    std::vector<bool> taken(seats.size(), false);
    for (const bool stays : {true, false})
    {
        for (std::size_t p = 0; p < people.size(); ++p)
        {
            if (out[p] >= 0)
            {
                continue;
            }
            float nearest = 1.0e9f;
            for (std::size_t s = 0; s < seats.size(); ++s)
            {
                const Vec3& at = seats[s].feet;
                const float away = std::hypot(std::hypot(at.x - people[p].x, at.z - people[p].z), at.y - people[p].y);
                if (!taken[s] && away < nearest && (!stays || (seats[s].used && away <= step)))
                {
                    nearest = away;
                    out[p] = static_cast<int>(s);
                }
            }
            if (out[p] >= 0)
            {
                taken[static_cast<std::size_t>(out[p])] = true;
            }
        }
    }
    return out;
}

/// Whether Nagi at `her` is so near that `p` is hers: the head is half turned to her or more (stand::HeadTurn), and a talk may begin.
/// WHY over the ground: her eyes are 1.5 m above the feet of the other. Who listens (stand::Idle::Listen) stays with the singer.
inline bool Attends(const Placed& p, const Vec3& her)
{
    return p.idle != stand::Idle::Listen && std::hypot(her.x - p.feet.x, her.z - p.feet.z) < 0.5f * (stand::kTurnsAll + stand::kTurnsNone) && std::fabs(her.y - p.feet.y) < stand::kTurnsNone;
}

/// Whether `p` turns to the one beside them for a word: not who came for Suzu, their eyes stay with her.
inline bool Chats(const Placed& p)
{
    return p.idle != stand::Idle::Watch && p.idle != stand::Idle::Listen;
}

/// Whether `p` claps for the singer: that act is keyed from the standing loop, and out of a loop of their own it would end in a jump.
inline bool Claps(const Placed& p)
{
    return p.does.empty() || p.does == "stand";
}

/// UNITS: metres: farther off a figure is under 60 pixels tall and keeps its pose. WHY: a skirt costs the CPU 0.5 to 1 ms
inline constexpr float kLives = 25.0f;

/// Whether one who stands at `feet` moves: near Nagi's eyes, or near the camera of a picture of the story, which may be far from her.
/// WHY both: in the shots of the song she is on the hill, and by her alone the singer and all who listen stood frozen.
inline bool Lives(const Vec3& feet, const Vec3& her, const Vec3& camera)
{
    const auto within = [&](const Vec3& eye) { return std::hypot(feet.x - eye.x, feet.y - eye.y, feet.z - eye.z) < kLives; };
    return within(her) || within(camera);
}

/// Who `p` listens to among `people`, nullptr: nobody. It is Suzu, in the same moment, up to 8 m away and before them.
inline const Placed* HeardBy(const Placed& p, const std::vector<Placed>& people)
{
    constexpr float kHeard = 8.0f; // UNITS: metres
    constexpr float kBefore = 0.5f; // the cosine of 60 degrees to either side
    constexpr float kLevel = 2.0f;  // UNITS: metres up or down: the stage is a step high, a floor is more
    if (p.startled || (p.idle != stand::Idle::Stand && p.idle != stand::Idle::Watch && p.idle != stand::Idle::Listen && p.idle != stand::Idle::Sit))
    {
        return nullptr;
    }
    for (const Placed& singer : people)
    {
        const float x = singer.feet.x - p.feet.x;
        const float z = singer.feet.z - p.feet.z;
        const float away = std::hypot(x, z);
        if (singer.name == "suzu" && p.name != "suzu" && (singer.states & p.states) != 0 && away < kHeard && std::fabs(singer.feet.y - p.feet.y) < kLevel &&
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
/// in the way, whose body the line between the two goes through or who is so near before the camera that a third of the picture is theirs, else 1.
/// Round the body and before the camera it falls softly, so that whoever she runs past fades and does not blink.
/// WHY not the camera pulled in as before a wall: it would jump at everybody she walks past.
inline constexpr float kGhost = 0.25f;
inline float SeenShare(const Vec3& eye, const Vec3& her, const Vec3& feet)
{
    constexpr float kBody = 0.38f;   // UNITS: metres round the middle: shoulders and sleeves ...
    constexpr float kRound = 0.45f;  // ... and as much farther out nothing is left out
    constexpr float kTall = 1.85f;   // UNITS: metres
    constexpr float kBeside = 0.45f; // UNITS: metres: who is this near to her stands with her and hides little
    constexpr float kNear = 1.1f;    // UNITS: metres from the camera. TUNE: 0.8 .. 1.4
    constexpr float kFrom = 0.8f;    // UNITS: metres before kNear in which it begins
    constexpr float kSoft = 0.3f;    // UNITS: metres, the other edges
    const auto rise = [](float from, float over, float v)
    {
        const float t = std::clamp((v - from) / over, 0.0f, 1.0f);
        return t * t * (3.0f - 2.0f * t);
    };
    const float x = her.x - eye.x;
    const float z = her.z - eye.z;
    const float length = std::max(std::hypot(x, z), 0.001f);
    const float ahead = ((feet.x - eye.x) * x + (feet.z - eye.z) * z) / length;
    float close = 0.0f;
    if (ahead > 0.0f && eye.y > feet.y)
    {
        close = (1.0f - rise(kNear, kFrom, std::hypot(feet.x - eye.x, feet.z - eye.z))) * rise(kBeside, kSoft, std::hypot(feet.x - her.x, feet.z - her.z)) *
                rise(0.0f, kSoft, feet.y + kTall + 2.0f * kSoft - eye.y);
    }
    // the place on the line nearest to the person, seen from above, in metres from the eye
    const float along = std::clamp(ahead, 0.0f, length);
    const float across = std::hypot(eye.x + x * along / length - feet.x, eye.z + z * along / length - feet.z);
    const float height = eye.y + (her.y - eye.y) * along / length;
    const float between = height > feet.y && height < feet.y + kTall ? rise(kBeside, kSoft, length - along) * (1.0f - rise(kBody, kRound, across)) : 0.0f;
    return 1.0f - (1.0f - kGhost) * std::max(close, between);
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
