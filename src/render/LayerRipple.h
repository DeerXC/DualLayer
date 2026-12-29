// LayerRipple.h - the timing of the change from one scenery to another: a circle that opens from one point of the screen.
// Owns:      the scenery on the screen, the one it goes to, and how far the circle has opened (0 .. 1). It knows nothing
//            about Direct3D, so it is tested without a window; Models turns the numbers into pixels.
// Rules:     idle      = the whole screen shows one scenery: OnScreen and Target are the same.
//            GoTo      = the circle opens and shows the Target inside, OnScreen outside. With 0 seconds: a cut.
//            Two shapes: Round, the circle, for the way back; Print, for the way into a photo: the square of the viewfinder stands for
//                        a moment as a print with its white edge, then comes nearer until it is the whole picture.
//            One change at a time: a GoTo while a ripple runs is refused, so a circle never changes what it shows.
//            When the circle has covered the whole screen, the target is the scenery on the screen.
// Rejected:  a circle that turns round and closes again (it made sense while there were two moments and one key): with any
//            pair, the scenery asked for next need not be the one the circle came from.
// Threading: main thread only.
#pragma once

#include "scene/Scenery.h"

#include <algorithm>
#include <cmath>

namespace dl
{

class LayerRipple
{
  public:
    enum class Shape
    {
        Round,
        Print
    };
    static constexpr float kStands = 0.5f;      ///< the part of the time in which the print only stands there: its caption is read. TUNE: 0.3 .. 0.6
    static constexpr float kFills = 0.78f;      ///< and the part after which it fills the screen: the rest is the eye getting used to the light
    static constexpr float kPrintLonger = 1.6f; ///< a print takes this many times the seconds of the circle
    static constexpr float kPrintFirst = 2.5f;  ///< and the first of a game this many

    /// Goes to `target` in `seconds`; 0 (or less) is a cut. False, and nothing changes, while a ripple runs.
    bool GoTo(const scene::Scenery& target, float seconds, Shape shape = Shape::Round)
    {
        if (m_moving)
        {
            return false;
        }
        m_target = target;
        m_shape = shape;
        if (m_onScreen == target || !(seconds > 0.0f)) // (a NaN is a cut)
        {
            m_onScreen = target;
            return true;
        }
        m_seconds = seconds;
        m_progress = 0.0f;
        m_moving = true;
        return true;
    }

    /// Opens `target` to `progress` (0 .. 1) and keeps the circle there: Update moves it no further. For --shots and
    /// --perf (tools/perf.ps1): the picture and the cost of a change are taken from a ripple that stands still.
    void Hold(const scene::Scenery& target, float progress)
    {
        m_target = target;
        m_shape = Shape::Round;
        m_seconds = 0.0f;
        m_progress = std::clamp(progress, 0.0f, 1.0f);
        m_moving = true;
    }

    /// deltaSeconds: the time of the last frame.
    void Update(float deltaSeconds)
    {
        if (!m_moving || m_seconds <= 0.0f)
        {
            return; // idle, or held (Hold)
        }
        m_progress += deltaSeconds / m_seconds;
        if (m_progress >= 1.0f)
        {
            m_onScreen = m_target; // it has covered the screen
            m_progress = 0.0f;
            m_moving = false;
        }
    }

    bool Active() const
    {
        return m_moving;
    }

    /// The scenery outside the circle (idle: the one on the screen).
    const scene::Scenery& OnScreen() const
    {
        return m_onScreen;
    }

    /// The scenery inside the circle, the one the screen is going to show (idle: the one on the screen).
    const scene::Scenery& Target() const
    {
        return m_target;
    }

    Shape Opens() const
    {
        return m_shape;
    }

    /// The part of the time that has passed, 0 .. 1.
    float Passed() const
    {
        return m_progress;
    }

    /// How far it has opened, 0 .. 1. The circle is fast at the start and slow at the end, like a wave; the print is slow at the
    /// start and fast at the end, like a thing one walks up to and through.
    float Opened() const
    {
        if (m_shape == Shape::Print)
        {
            const float gone = std::clamp((m_progress - kStands) / (kFills - kStands), 0.0f, 1.0f);
            return gone * gone;
        }
        const float rest = 1.0f - std::clamp(m_progress, 0.0f, 1.0f);
        return 1.0f - rest * rest * rest;
    }

  private:
    scene::Scenery m_onScreen;
    scene::Scenery m_target;
    Shape m_shape = Shape::Round;
    float m_seconds = 0.0f;  // UNITS: seconds for the circle to open completely; 0 while it is held
    float m_progress = 0.0f; // 0 .. 1: the part of those seconds that has passed
    bool m_moving = false;
};

/// The square of a print in the middle of the screen, UNITS: screen heights.
struct PrintSquare
{
    float half; ///< half the side of its picture
    float edge; ///< the paper to the left, to the right and above
    float foot; ///< the paper below, where the caption stands
};

/// The print that is `opened` (LayerRipple::Opened) of the way from the finder's square, `finder` high, to the whole screen. Its paper
/// is a part of the picture's size, so it grows with it as a thing that comes nearer does.
inline PrintSquare PrintAt(float opened, float finder, float aspect)
{
    constexpr float kEdge = 0.075f; // TUNE: 0.05 .. 0.12
    constexpr float kFoot = 0.2f;   // TUNE: 0.15 .. 0.25: as an instant photo has it; the finder's square leaves 0.28 below it
    const float from = 0.5f * finder;
    const float to = 0.5f * (aspect > 1.0f ? aspect : 1.0f);
    const float half = from + (to - from) * opened;
    return {half, kEdge * half, kFoot * half};
}

/// Distance (in screen-height units) from the centre of the ripple to the farthest corner of the screen. `centerX` and
/// `centerY` are 0 .. 1 over the screen, `aspect` is width / height. A circle with this radius covers the whole screen.
inline float FarthestCornerDistance(float centerX, float centerY, float aspect)
{
    // (no std::max here: windows.h may define max as a macro before this header is read, see docs/CONVENTIONS.md)
    const float farX = centerX > 1.0f - centerX ? centerX : 1.0f - centerX;
    const float farY = centerY > 1.0f - centerY ? centerY : 1.0f - centerY;
    const float dx = farX * aspect;
    return std::sqrt(dx * dx + farY * farY);
}

} // namespace dl
