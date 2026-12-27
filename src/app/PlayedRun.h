// PlayedRun.h - a played run (--play) as it goes on: which steps of the script (app/Script.h) are due in this frame, the way she is
// walked along, and the eye of a film. The session does what a step asks (keys, window, files); what comes when is decided here.
// Steps:  an input step is given once, in the frame it stands at or the first after it, before the keys are read; a report once, after
//         the frame is drawn. The words over the picture (`overlay`) are a state of the run, so it is kept here.
// Wait:   the clock of the script stands while the game holds her, so Frame() is the script's number, not the count of frames drawn.
//         Rejected: every number of a script written again whenever a scene changes its length, which moved three scripts by hand.
// Walk:   a point is passed within 0.25 m. With no point passed for 3 s she is held up, and the walk ends.
// Film:   from the first `eye` on, the picture is the film's, and the game's own view goes on under it.
// Plain C++, no Windows: tested without a window (tests/test_playedrun.cpp).
#pragma once

#include "app/Script.h"
#include "scene/FramedShot.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <utility>
#include <vector>

namespace dl::script
{

class PlayedRun
{
  public:
    static constexpr int kWaitFrames = 1800; ///< 30 s: no scene holds her for so long

    void Set(std::vector<Step> steps)
    {
        *this = PlayedRun{};
        m_steps = std::move(steps);
    }

    /// False in a normal run: no script was given.
    bool Active() const
    {
        return !m_steps.empty();
    }

    int Frame() const
    {
        return m_frame;
    }

    /// One frame is over. While the script waits its clock stands; false then.
    bool NextFrame()
    {
        ++(m_waiting ? m_waited : m_frame);
        return !m_waiting;
    }

    /// Before the keys are read: `free` says that the game lets her walk, which ends a wait. False when a wait ends without it.
    bool Look(bool free)
    {
        const bool late = m_waiting && !free && m_waited >= kWaitFrames;
        m_waiting = m_waiting && !free && !late;
        return !late;
    }

    /// The run goes on at `frame` in a new session (a new game from the title): what stands before it is done. Only `overlay` still
    /// counts, so a film stays without words.
    void SkipTo(int frame)
    {
        m_frame = frame;
        for (; m_input < m_steps.size() && m_steps[m_input].frame < frame; ++m_input)
        {
            Keep(m_steps[m_input]);
        }
        while (m_report < m_steps.size() && m_steps[m_report].frame < frame)
        {
            ++m_report;
        }
    }

    /// The next step that is due before the keys are read; null when there is none left in this frame. Reports and pictures come too:
    /// they are done after the frame is drawn, and the caller passes over them here.
    const Step* NextInput()
    {
        if (m_waiting || m_input == m_steps.size() || m_steps[m_input].frame > m_frame)
        {
            return nullptr;
        }
        const Step& step = m_steps[m_input++];
        Keep(step);
        m_waiting = step.kind == Step::Kind::Wait;
        m_waited = 0;
        return &step;
    }

    /// The next report that is due after the frame is drawn; null when there is none left.
    const Step* NextReport()
    {
        while (!m_waiting && m_report < m_steps.size() && m_steps[m_report].frame <= m_frame)
        {
            const Step& step = m_steps[m_report++];
            if (step.kind == Step::Kind::Report)
            {
                return &step;
            }
        }
        return nullptr;
    }

    /// The files this frame's picture is written to.
    std::vector<const Step*> Pictures() const
    {
        std::vector<const Step*> found;
        for (const Step& step : m_steps)
        {
            if (!m_waiting && step.kind == Step::Kind::Picture && step.frame == m_frame)
            {
                found.push_back(&step);
            }
        }
        return found;
    }

    /// Whether the words, the prompts and the menu are drawn.
    bool Overlay() const
    {
        return m_overlay;
    }

  private:
    void Keep(const Step& step)
    {
        m_overlay = step.kind == Step::Kind::Overlay ? step.width != 0 : m_overlay;
    }

    std::vector<Step> m_steps; ///< by frame
    std::size_t m_input = 0;   ///< the next step of NextInput
    std::size_t m_report = 0;  ///< the next step of NextReport
    int m_frame = 0;           ///< the script's clock: frames run so far, without those it waited
    int m_waited = 0;          ///< frames of the present wait
    bool m_waiting = false;
    bool m_overlay = true;
};

/// She walks along points on the ground, W held and the view turned to the next one.
class GuidedWalk
{
  public:
    static constexpr float kThere = 0.25f;   ///< UNITS: metres: a point is passed this near (the points are cells of 0.5 m)
    static constexpr float kAhead = 1.0f;    ///< UNITS: metres along the way to the place she steers for
    static constexpr int kStillFrames = 180; ///< 3 s without a point passed: she is held up
    static constexpr int kGiveUpFrames = 30; ///< a point this near for so long and not passed has somebody on it: the next one is tried
    static constexpr float kNear = 1.2f;     ///< UNITS: metres, for that

    enum class State
    {
        None,  ///< no walk
        On,    ///< to `yaw`
        There, ///< the last point was passed in this frame: the walk is over
        Held   ///< she stands still: the walk is over
    };

    struct Step
    {
        State state = State::None;
        float yaw = 0.0f;      ///< UNITS: radians
        int frames = 0;        ///< since the walk began
        std::size_t point = 0; ///< the one she walks to, from 1
    };

    /// False: no points, no walk.
    bool Start(std::vector<Vec3> way, int frame)
    {
        m_way = std::move(way);
        m_at = 0;
        m_from = m_moved = m_tried = frame;
        return !m_way.empty();
    }

    std::size_t Points() const
    {
        return m_way.size();
    }

    /// The game holds her in this frame: no time is counted against her.
    void Waits(int frame)
    {
        m_moved = m_tried = frame;
    }

    Step Update(const Vec3& feet, int frame)
    {
        if (m_way.empty())
        {
            return {};
        }
        const auto off = [&](std::size_t point) { return std::hypot(m_way[point].x - feet.x, m_way[point].z - feet.z); };
        while (m_at < m_way.size() && off(m_at) < kThere)
        {
            ++m_at;
            m_moved = m_tried = frame;
        }
        if (m_at + 1 < m_way.size() && frame - m_tried > kGiveUpFrames && off(m_at) < kNear)
        {
            ++m_at; // `m_moved` stays: who is truly held up is told so all the same
            m_tried = frame;
        }
        Step step{State::On, 0.0f, frame - m_from, m_at + 1};
        if (m_at == m_way.size() || frame - m_moved > kStillFrames)
        {
            step.state = m_at == m_way.size() ? State::There : State::Held;
            m_way.clear();
            return step;
        }
        const Vec3 to = Ahead(feet);
        step.yaw = std::atan2(to.x - feet.x, to.z - feet.z);
        return step;
    }

  private:
    /// The place on the way itself a little ahead of her. Steered for the next point, which may be the far end of a stair, a body
    /// that takes a corner in an arc stays beside the way and passes the foot of the stair.
    Vec3 Ahead(const Vec3& feet) const
    {
        const Vec3& to = m_way[m_at];
        if (m_at == 0)
        {
            return to;
        }
        const Vec3& from = m_way[m_at - 1];
        const float x = to.x - from.x;
        const float z = to.z - from.z;
        const float length = std::hypot(x, z);
        if (length <= kAhead)
        {
            return to;
        }
        const float along = ((feet.x - from.x) * x + (feet.z - from.z) * z) / length;
        const float share = std::clamp((along + kAhead) / length, 0.0f, 1.0f);
        return {from.x + x * share, to.y, from.z + z * share};
    }

    std::vector<Vec3> m_way; ///< empty: no walk
    std::size_t m_at = 0;    ///< the next point
    int m_from = 0;          ///< the frame the walk began
    int m_moved = 0;         ///< the frame the last point was passed
    int m_tried = 0;         ///< the frame the point she walks to became the next one
};

/// The camera of a film of the game: it goes to a pose in some seconds and stays.
class FilmEye
{
  public:
    /// From the view `now`; 0 seconds: a cut.
    void Start(const CameraPose& now, const CameraPose& to, float seconds)
    {
        m_under = Active() ? m_under : now; // the first one: until now the view was the game's own
        m_from = now;
        m_to = to;
        m_seconds = seconds;
        m_for = 0.0f;
    }

    bool Active() const
    {
        return m_for >= 0.0f;
    }

    /// The game's own view of the last frame, which the player goes on with.
    const CameraPose& Under() const
    {
        return m_under;
    }

    /// The film's view `dt` seconds on, over the game's own view `under`.
    CameraPose View(const CameraPose& under, float dt)
    {
        m_under = under;
        m_for += dt;
        const float t = m_seconds > 0.0f ? std::min(1.0f, m_for / m_seconds) : 1.0f;
        return Mix(m_from, m_to, t * t * (3.0f - 2.0f * t));
    }

  private:
    CameraPose m_from{};
    CameraPose m_to{};
    CameraPose m_under{};
    float m_seconds = 0.0f;
    float m_for = -1.0f; ///< UNITS: seconds since the last Start; negative: none yet
};

} // namespace dl::script
