// ClipChange.h - a figure goes from what it plays to something else (app/Cast.h): the two run side by side for a moment, and the
//               pose is blended from one to the other.
// Two and no more: who begins a change within a change makes `now` the pose that is shown before Start (CastPlay::Change), or the
//             part of the oldest one would be gone from one frame to the next.
// Plain C++, no Windows: tested without a window (tests/test_cast.cpp).
#pragma once

#include <algorithm>

namespace dl
{

/// `Playing` has a member `loop`, the clip that is played, nullptr: none.
template <class Playing>
struct ClipChange
{
    Playing now{};
    Playing before{};   ///< what `now` came in place of; it matters while Mixes()
    float mixed = 1.0f; ///< 0 .. 1: how far it has

    /// Nothing is played, and there is nothing to go back to: the figure stands somewhere else, or in another scene.
    void Clear()
    {
        *this = ClipChange{};
    }

    bool Mixes() const
    {
        return mixed < 1.0f;
    }

    /// Plays `next` from here on, of the same clip or another; what is on now is what it is blended from.
    void Start(const Playing& next)
    {
        before = now;
        now = next;
        mixed = before.loop == nullptr ? 1.0f : 0.0f;
    }

    /// Moves the change on by `dt` of its `seconds`; how much of the pose is that of `now`.
    float MoveOn(float dt, float seconds)
    {
        mixed = std::min(1.0f, mixed + dt / seconds);
        return Share();
    }

    float Share() const
    {
        return mixed * mixed * (3.0f - 2.0f * mixed);
    }
};

} // namespace dl
