// CastPlay.h - what a person plays (app/Cast.h): the loop of their idle, and now and then a small act over it.
// Acts:    <loop>_1, <loop>_2 .. are a person's own; <loop>_ask and <loop>_answer are for two who stand together (data/company.tsv):
//          one asks, the other answers a second later; listen_1 .. are for those who hear Suzu, and one who begins it draws the
//          others after them; <loop>_greet is for Nagi, once as she comes near, and again when she has been away.
//          A person without a clip of the name goes without the act.
// Blended: an act is keyed from the first pose of its loop and back to it (tools/skin/keyed.py). It may begin anywhere in the
//          loop, so the start is blended; the end is not, the loop goes on from its first pose. A change that begins within
//          another one starts from the pose on the screen, as the player's do (render/ClipStates.h).
// Nagi:    who attends to her or talks begins nothing, and what they were about is let go, but for the greeting.
// Plain C++, no Windows: tested without a window (tests/test_castplay.cpp).
#pragma once

#include "app/ClipChange.h"
#include "render/SkinClip.h"
#include "scene/CastList.h"

#include <string>
#include <vector>

namespace dl
{

class CastPlay
{
  public:
    /// The loop a figure is in, and the small act played over it.
    struct Playing
    {
        const SkinClip* loop = nullptr;
        float cycle = 0.0f;            ///< 0 .. 1 of the loop
        const SkinClip* act = nullptr; ///< it starts and ends in the pose of the loop at 0
        float actSeconds = 0.0f;       ///< UNITS: seconds since the act began
        ClipPose held{};               ///< not empty: this pose, which stands still, in place of both

        /// By the metres walked and the time (`left`: Around::left); an act that is over gives way to the loop.
        void MoveOn(float metres, float left, float dt);
        ClipPose Pose(std::size_t joints) const;
    };

    /// What goes on round a person in this frame.
    struct Around
    {
        bool busy = false;    ///< Nagi is near, or a line of theirs is said
        bool listens = false; ///< to the singer
        bool company = false; ///< the other one of the two is there and CanAnswer
        cast::Rest rest;      ///< between two acts
        float left = -1.0f;   ///< UNITS: metres to the end of the way; under 0: it is not known
        float nagi = 1.0e6f;  ///< UNITS: metres to her
        bool faces = false;   ///< she is before them, where they see her
    };

    /// An act begun in this frame that concerns others.
    enum class Begun
    {
        Nothing, ///< none, or one of their own
        Ask,     ///< the other one is to answer
        Listen,  ///< the others who listen join in
        LetGo,   ///< what was between the two is over before its time: no answer is owed
    };

    /// A person called `name`, whose model has `joints`, stands somewhere: nothing is played yet.
    void Start(const std::string& name, std::size_t joints);
    /// Plays `loop` from here on (nullptr: the figure has none). `work`: from its first pose, as what is done has a beginning;
    /// others start somewhere in it, so that two people never breathe together.
    void Loop(const SkinClip* loop, bool work = false);
    /// Moves on by a frame and begins an act of `clips` when it is time for one.
    Begun MoveOn(const std::vector<SkinClip>& clips, const Around& around, float metres, float dt);
    /// Begins the act that ends in `act` (_answer, or listen_1 as a whole) in `seconds`, if nothing comes between.
    void Owe(const std::string& act, float seconds);
    /// The other one has let go: what was owed to them is not.
    void LetOff();
    /// The pose of this frame.
    ClipPose Pose() const;

    const SkinClip* Now() const { return m_plays.now.loop; }
    /// In the loop called `loop`, between the shares `from` and `to` of it.
    /// In that part of the loop; in an act out of the loop too, when the part is the whole of it: a net on the knees stays there as its owner looks up.
    bool In(const std::string& loop, float from, float to) const
    {
        const bool whole = from <= 0.0f && to >= 1.0f;
        return Now() != nullptr && Now()->name == loop && (whole || (!Acts() && m_plays.now.cycle >= from && m_plays.now.cycle < to));
    }
    bool Acts() const { return m_plays.now.act != nullptr; }
    /// The act that is on is the one for Nagi.
    bool Greets() const;
    /// Free to be asked: no act, no change, nothing owed.
    bool Free() const { return Now() != nullptr && !Acts() && !m_plays.Mixes() && m_owed.empty(); }
    /// Free, and has a clip of `clips` to answer with.
    bool CanAnswer(const std::vector<SkinClip>& clips) const;
    /// Turned to the other one of the two: asking, being asked or answering.
    bool WithCompany() const { return m_withCompany; }

  private:
    /// To `next` in `seconds`; within another change from the pose that is shown.
    void Change(const Playing& next, float seconds);
    void Begin(const SkinClip& act);
    /// Whether she has just come near, and has not been greeted since she was last away.
    bool Meets(const Around& around);
    /// Nagi is here, or a line is said: back to the loop, and nothing is owed.
    Begun LetGo();
    /// The owed act begins when its time has come and nothing else is on.
    void Pay(const std::vector<SkinClip>& clips, float dt);
    /// One of `<of>_1`, `<of>_2` .., the clock says which; nullptr: there are none.
    const SkinClip* OwnAct(const std::vector<SkinClip>& clips, const std::string& of);

    std::string m_name;
    std::size_t m_joints = 0;
    ClipChange<Playing> m_plays;
    float m_seconds = 0.3f; ///< UNITS: seconds of the change that is on
    cast::ActClock m_clock;
    std::string m_owed;     ///< the act that is to come
    float m_owedIn = 0.0f;  ///< UNITS: seconds until it does
    bool m_askNext = false; ///< every second act is one for two
    bool m_withCompany = false;
    bool m_met = false;     ///< Nagi has been greeted, and has not been away since
};

} // namespace dl
