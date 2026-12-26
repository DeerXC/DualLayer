// StairAhead.h - the stair under her feet or a step ahead of them: how much of it the gait shows, which way it goes, and how far its
// treads are apart.
// Tread:   the nearest tread ahead along her heading, looked for further off the faster she goes, so the stride and the pace are the
//          stair's as the first tread is met. Found only there, the last long stride of a run landed two treads up with the knee at
//          the chest, and down its hips fell to 0.44 m.
// Grade:   the rise of the solid floor over a tread and a half from there. The solid of a stair is a ramp (tools/map/island/land.py), so a
//          slope without treads has a grade as well, and only the treads make it a stair.
// Eased:   the share comes and goes over a tenth of a second, and the going with it: a stair that winds changes from tread to tread.
// UNITS:   metres, seconds.
// Plain C++, no Windows: tested without a window (tests/test_stairahead.cpp).
#pragma once

#include <algorithm>
#include <cmath>

namespace dl::town
{

class StairAhead
{
  public:
    static constexpr float kAhead = 0.35f;     ///< UNITS: metres: a tread and a half: the grade is taken over it
    static constexpr float kSooner = 0.2f;     ///< UNITS: seconds of her speed that she looks further
    static constexpr float kStep = 0.1f;       ///< UNITS: metres between two places looked at
    static constexpr float kWhole = 0.40f;     ///< the grade from which the gait of a stair is shown whole (the town's: 0.45 to 0.60)
    static constexpr float kLevel = 0.2f;      ///< a grade under this says nothing of the treads
    static constexpr float kRiser = 0.17f;     ///< UNITS: metres: every stair of the town (tools/map/island/land.py STAIR)
    static constexpr float kSeconds = 0.10f;   ///< the time constant it comes and goes with

    /// One frame at `speed`. `tread(along)`: a tread lies `along` metres ahead of her feet; `floor(along, y)`: the height of the solid
    /// floor there, false for none.
    template <typename Tread, typename Floor>
    void Update(bool grounded, float speed, float dt, const Tread& tread, const Floor& floor)
    {
        const float reach = kAhead + kSooner * speed;
        float first = 0.0f; // the nearest tread ahead
        while (first <= reach && !tread(first))
        {
            first += kStep;
        }
        const float eased = 1.0f - std::exp(-dt / kSeconds);
        float up = 0.0f;
        float down = 0.0f;
        float want = 0.0f;
        if (grounded && first <= reach && floor(first + kAhead, up) && floor(first, down))
        {
            const float grade = (up - down) / kAhead;
            want = std::clamp(grade / kWhole, -1.0f, 1.0f);
            if (std::fabs(grade) > kLevel)
            {
                const float going = std::clamp(kRiser / std::fabs(grade), 0.2f, 0.7f);
                m_going += (going - m_going) * (m_share == 0.0f ? 1.0f : eased);
            }
        }
        m_share += (want - m_share) * eased;
        m_share = std::fabs(m_share) < 0.01f ? 0.0f : m_share;
    }

    /// -1 .. 1: how much of a stair is under her, going down below 0.
    float Share() const
    {
        return m_share;
    }
    /// UNITS: metres from tread to tread.
    float Going() const
    {
        return m_going;
    }
    /// The factor on a pace of `level` metres a second on the flat, whose gait goes at `there` on this stair (0: it has none).
    float Pace(float level, float there) const
    {
        return there > 0.0f && level > there ? 1.0f + (there / level - 1.0f) * std::fabs(m_share) : 1.0f;
    }

  private:
    float m_share = 0.0f;
    float m_going = 0.32f;
};

} // namespace dl::town
