// ScenePlay.h - the scene side of the game in one place: the Day, the moment Nagi is in, the camera at her eye, the way
// back to the night and the save (docs/DESIGN.md 3.1, 4, 12.1).
// Who calls: app/TownSession, once a frame. It says what the keys and the body do (Input) and is given back what to do
//            (Output): go to a moment, put the body somewhere. ScenePlay draws nothing and moves nothing itself, so
//            it is tested without a window (tests/test_viewfinder.cpp). Rejected: this logic as members of
//            TownSession, which has many and needs a window.
// Entering:  the photo decides where she appears (DESIGN 3, rule 2): on its spot, looking along it.
// Back:      Tab held for `returnSeconds`. She stays where she stands; where the night has no room for her there
//            (ruins, water), she goes to where she entered the last photo (DESIGN 3.1), which is a place of the night.
// Lessons:   the raise, the photo laid on the view, the shutter and the hold of Tab are each explained until they are done once (DESIGN 10.6). A save
//            is written by a return, so whoever has one has done them all: no mark of its own is saved.
//            The first photo was put before her. The second one she has to find, so near the spots of the aerial the raise and the way
//            onto the spot are told once more, until any second photo is entered: that too is read from the day.
// Lines:     what she ties where (scene/Ties.h). With a line in her hands the camera stays down; leaving the moment
//            lets it go. The storm's results are worked out on each return, before the save.
// Saving:    on each return to the night, by itself, and as the game is left (Leave; DESIGN 4). With no path (a shot, a played script) nothing is
//            read or written, so a test run never touches the player's save.
// UNITS:     metres, seconds, radians.
#pragma once

#include "scene/Day.h"
#include "scene/Ledger.h"
#include "scene/PhotoSpots.h"
#include "scene/Ties.h"
#include "scene/Viewfinder.h"

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <functional>
#include <set>
#include <string>
#include <system_error>

namespace dl
{

class ScenePlay
{
  public:
    static constexpr float kReturnSeconds = 1.0f; ///< DESIGN 3.1: hold Tab for about 1 s
    static constexpr const char* kSecondPhoto = "aerial_bent"; ///< the known fact from which on the second photo is looked for
    static constexpr float kNearSpot = 10.0f; ///< UNITS: metres from a spot at which the raise is told for it. TUNE: 6 .. 15
    static constexpr float kLookAround = 25.0f;   ///< UNITS: seconds in the first photo before the way back is taught: said at once, it sends her back before she has looked. TUNE: 15 .. 40

    /// The act to explain now, if any.
    enum class Lesson
    {
        None,
        Raise,
        Step, ///< a photo shows, and she does not stand on its spot
        LineUp,
        Shutter,
        Return
    };

    /// Where the body is put and where it looks.
    struct Place
    {
        Vec3 feet{};
        float yaw = 0.0f;
        float pitch = 0.0f;
    };

    struct Input
    {
        photo::Viewfinder::Input camera; ///< its `moment` is filled in here
        bool returnHeld = false;
        /// Whether the body as it stands has room in the night; asked only in the frame of a return.
        std::function<bool()> fitsNight;
    };

    struct Output
    {
        bool go = false;                      ///< the moment changes in this frame
        day::Moment to = day::Moment::Night;  ///< to this one
        bool place = false;                   ///< and the body goes to `at`; false: it stays where it is
        Place at;
        std::string error; ///< the save could not be written, or the rules not read; empty: nothing went wrong
    };

    photo::PhotoSpots& Spots()
    {
        return m_spots;
    }
    const photo::PhotoSpots& Spots() const
    {
        return m_spots;
    }
    tie::Ties& Ties()
    {
        return m_ties;
    }
    const tie::Ties& Ties() const
    {
        return m_ties;
    }
    /// The table of the day (BORROWS: the town outlives the play). Without one a return works nothing out.
    void SetRules(const ledger::Table* rules)
    {
        m_rules = rules;
    }
    const photo::Viewfinder& Camera() const
    {
        return m_camera;
    }
    void SetSettings(const photo::ViewfinderSettings& settings)
    {
        m_camera.SetSettings(settings);
    }
    day::Day& Progress()
    {
        return m_day;
    }
    const day::Day& Progress() const
    {
        return m_day;
    }
    day::Moment Moment() const
    {
        return m_moment;
    }
    /// The photo she entered last; empty after a return to the night, and in a moment she was put into from there without one.
    const std::string& Through() const
    {
        return m_through;
    }
    /// 0 .. 1: how much of the hold of Tab is done.
    float Returning() const
    {
        return std::min(m_held / kReturnSeconds, 1.0f);
    }

    /// Whether she has come back from a photo once, in this run or in the one saved.
    bool Returned() const
    {
        return m_returned;
    }

    Lesson Teaching() const
    {
        if (m_returned && !SeeksSecond())
        {
            return Lesson::None;
        }
        if (m_moment != day::Moment::Night)
        {
            const bool done = m_day.Where("door_lantern", day::Moment::Noon) == "eaves"; // she has said herself that she goes back to see it burn
            return !done && m_within < kLookAround ? Lesson::None : Lesson::Return;
        }
        if (m_camera.Matched())
        {
            return Lesson::Shutter;
        }
        if (m_camera.Shown() != nullptr)
        {
            return m_camera.OnSpot() ? Lesson::LineUp : Lesson::Step;
        }
        return m_camera.Reach() > 0.0f ? Lesson::None : Lesson::Raise;
    }

    /// The screen went to `moment` by something else than a photo or a return (a developer's key or start), the body at
    /// `here`: play goes on in that moment.
    void Follow(day::Moment moment, const Place& here)
    {
        m_ties.LetGo(m_moment, m_day);
        m_left = here; // a return from it needs a place that is not the origin of the map
        m_moment = moment;
        m_held = 0.0f;
    }

    /// Where the save is, read now when there is one. False, with `error`, when there is one that cannot be read: the
    /// Day is then a new one, and the unreadable file is kept (KeepAside).
    bool OpenSave(const std::filesystem::path& path, std::string& error)
    {
        m_path = path;
        std::error_code failed;
        if (path.empty() || !std::filesystem::exists(path, failed))
        {
            return true; // a new game
        }
        if (m_day.LoadFile(path, error))
        {
            m_returned = true;
            // the rules may have changed since: what it calls saved is asked of them now, and not first at the next return, which would undo it
            if (m_rules != nullptr)
            {
                tie::Storm(m_ties, *m_rules, m_day, error);
            }
            return true;
        }
        KeepAside(path, error);
        return false;
    }

    /// The save goes to `path` from now on: a new game, whose first return writes over an old save; empty: nothing is written (a
    /// chapter, which OpenSave has read from its own file). An old save that can be read is given up by the choice of a new
    /// game; one that cannot is kept (KeepAside), because the menu offered nothing else. False, with `error`, for that one.
    bool SaveTo(const std::filesystem::path& path, std::string& error)
    {
        m_path = path;
        std::error_code failed;
        day::Day old;
        if (path.empty() || !std::filesystem::exists(path, failed) || old.LoadFile(path, error))
        {
            return true;
        }
        KeepAside(path, error);
        return false;
    }

    Output Update(Input in)
    {
        in.camera.moment = m_moment;
        m_feet = in.camera.feet;
        Output out;
        const bool free = in.camera.allowed;
        in.camera.allowed = free && m_ties.Held() == nullptr; // both hands are on the line
        const photo::Spot* entered = m_camera.Update(in.camera, m_spots);
        if (entered != nullptr)
        {
            if (m_moment == day::Moment::Night)
            {
                // from noon or evening into another photo the place of the night stays the one she left it at
                m_left = {in.camera.feet, in.camera.yaw, in.camera.pitch};
            }
            m_day.Enter(entered->id);
            m_through = entered->id;
            m_moment = entered->moment;
            m_held = 0.0f;
            m_within = 0.0f;
            out.go = true;
            out.to = m_moment;
            out.place = true;
            out.at = {entered->stand, entered->yaw, entered->pitch};
            return out;
        }
        m_within = m_moment == day::Moment::Night ? 0.0f : m_within + in.camera.dt;
        const bool holding = in.returnHeld && free && m_moment != day::Moment::Night;
        m_held = holding ? m_held + in.camera.dt : 0.0f;
        if (m_held < kReturnSeconds)
        {
            return out;
        }
        m_held = 0.0f;
        Settle(out.error);
        m_returned = true;
        out.go = true;
        out.to = m_moment;
        out.place = in.fitsNight && !in.fitsNight();
        out.at = m_left;
        if (!WriteSave())
        {
            out.error += out.error.empty() ? "the save could not be written" : "; the save could not be written";
        }
        return out;
    }

    /// The game is left, by its window or from the menu: what she did since the last return is saved too. Inside a photo
    /// the storm is worked out first, as a return does, because a save goes on in the night. Not before the first photo is
    /// entered: a save tells the lessons to be done (Lessons), and there is nothing to keep but the opening. `shown`: the flags whose
    /// result the night has shown, null to keep no others. False when the save could not be written.
    bool Leave(const std::set<std::string>* shown = nullptr)
    {
        if (!m_returned && m_moment == day::Moment::Night)
        {
            return true;
        }
        std::string error; // the rules were read by the returns before: a fault in them was told there
        if (m_moment != day::Moment::Night)
        {
            Settle(error);
        }
        if (shown != nullptr)
        {
            m_day.KeepUnseen(*shown);
        }
        return WriteSave();
    }

  private:
    /// The second photo is still to be found, and she is near the spot of one she has not entered.
    bool SeeksSecond() const
    {
        const auto entered = std::count_if(day::Photos().begin(), day::Photos().end(), [this](const std::string& p) { return m_day.Entered(p); });
        if (m_moment != day::Moment::Night || entered > 1 || !m_day.Knows(kSecondPhoto))
        {
            return false;
        }
        const auto close = [this](const photo::Spot& s)
        { return s.placed && !m_day.Entered(s.id) && std::hypot(s.stand.x - m_feet.x, s.stand.z - m_feet.z) <= kNearSpot && std::fabs(s.stand.y - m_feet.y) < 2.0f; };
        return std::any_of(m_spots.All().begin(), m_spots.All().end(), close);
    }

    /// An unreadable save is copied to `path` + ".bad", as the next return writes a new save over `path`; `error` says so.
    static void KeepAside(const std::filesystem::path& path, std::string& error)
    {
        std::filesystem::path aside = path;
        aside += ".bad";
        std::error_code failed;
        std::filesystem::copy_file(path, aside, std::filesystem::copy_options::overwrite_existing, failed);
        error += failed ? "; it could not be kept as .bad" : "; it is kept as .bad";
    }

    /// Back to the night: a line in her hands is let go, and the table of the day says what the storm made of the rest.
    void Settle(std::string& error)
    {
        m_ties.LetGo(m_moment, m_day);
        m_moment = day::Moment::Night;
        m_through.clear();
        if (m_rules != nullptr)
        {
            tie::Storm(m_ties, *m_rules, m_day, error);
        }
    }

    /// Writes the Day to the save's path; true as well when there is none.
    bool WriteSave() const
    {
        if (m_path.empty())
        {
            return true;
        }
        std::error_code failed;
        std::filesystem::create_directories(m_path.parent_path(), failed); // SaveFile says when it is not there
        return m_day.SaveFile(m_path);
    }

    day::Day m_day;
    std::string m_through;
    day::Moment m_moment = day::Moment::Night; ///< a game starts, and goes on, in the night (DESIGN 4)
    photo::PhotoSpots m_spots;
    photo::Viewfinder m_camera;
    tie::Ties m_ties;
    const ledger::Table* m_rules = nullptr;
    Vec3 m_feet{}; ///< where she stands in this frame
    Place m_left;        ///< where she stood in the night as she entered the last photo from it
    float m_held = 0.0f; ///< UNITS: seconds Tab has been held
    float m_within = 0.0f; ///< UNITS: seconds in the photo entered last
    bool m_returned = false; ///< she has come back from a photo once, in this run or in the one saved
    std::filesystem::path m_path;
};

} // namespace dl
