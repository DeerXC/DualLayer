// LayerRipple.h - the timing of the change from one scenery to another: a circle that opens from one point of the screen.
// Owns:      the scenery on the screen, the one it goes to, and how far the circle has opened (0 .. 1). It knows nothing
//            about Direct3D, so it is tested without a window; Models turns the numbers into pixels.
// Rules:     idle      = the whole screen shows one scenery: OnScreen and Target are the same.
//            GoTo      = the circle opens and shows the Target inside, OnScreen outside. With 0 seconds: a cut.
//            Two shapes: Round, the circle, for the way back; Print, for the way into a photo: the scenery that is left stands still,
//                        a print with a white edge opens in the middle and lights it, then comes nearer until it is the whole picture.
//            Time: each side has a pace of its own (OuterPace, TargetPace): what is left stops at the shutter, and the night that opens
//                        on the way back hangs still before it falls.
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
    // the parts of the print's time, one after the other
    static constexpr float kStirs = 0.01f;  ///< a pace of less is none (TargetPace)
    static constexpr float kStops = 0.06f;  ///< the world stands still from here on. TUNE: 0.03 .. 0.1
    static constexpr float kOpens = 0.10f;  ///< until here nothing but that is seen; then the print comes up. TUNE: 0.08 .. 0.2
    static constexpr float kOpen = 0.18f;   ///< nothing of the night is seen through it any more
    static constexpr float kStands = 0.44f; ///< it all but stands until here, and its caption is read. TUNE: 0.35 .. 0.55
    static constexpr float kFills = 0.72f;  ///< it fills the screen: the rest is the eye getting used to the light
    static constexpr float kPrintLonger = 2.0f; ///< a print takes this many times the seconds of the circle
    static constexpr float kPrintFirst = 3.4f;  ///< and the first of a game this many
    static constexpr float kBackLonger = 1.4f;  ///< the way back to the night, whose rain hangs before it falls
    static constexpr float kFlies = 9.0f;       ///< UNITS: metres: how far the eye goes through the hanging rain on the way to the print. TUNE: 6 .. 14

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
            return gone * gone * gone;
        }
        const float rest = 1.0f - std::clamp(m_progress, 0.0f, 1.0f);
        return 1.0f - rest * rest * rest;
    }

    /// How solid the print is, 0 .. 1: it comes up out of the dark as light first.
    float Shows() const
    {
        return Printing() ? Smooth(kOpens, kOpen, m_progress) : 0.0f;
    }

    /// The size of the print before it is walked to, as a part of kPrintStands. WHY it creeps nearer: in a blind review of the filmed step a print
    /// that stood was a stop, and one that comes on by a tenth holds its breath.
    float Stands() const
    {
        return 0.90f + 0.10f * std::clamp((m_progress - kOpens) / (kStands - kOpens), 0.0f, 1.0f);
    }

    /// How fast the time of the scenery that is left runs, 0 .. 1: at the shutter it stops within kStops.
    float OuterPace() const
    {
        return Printing() ? 1.0f - Smooth(0.0f, kStops, m_progress) : 1.0f;
    }

    /// The same of the scenery that opens: a photo is alive as soon as it is seen; what stands behind the circle waits, and then goes on.
    float TargetPace() const
    {
        if (!m_moving || m_seconds <= 0.0f)
        {
            return 1.0f;
        }
        const float pace = Printing() ? (m_progress < kOpens ? 0.0f : 1.0f) : Smooth(0.45f, 0.95f, m_progress);
        return pace < kStirs ? 0.0f : pace; // WHY: cloth and bones divide by the step to have a speed, and one of 1e-12 s gives speeds that are none
    }

    /// How far the eye has gone through the hanging rain toward the print. UNITS: metres.
    float Flown() const
    {
        return Printing() ? kFlies * Opened() : 0.0f;
    }

    /// UNITS: metres a second: how fast it goes there (0 while the ripple is held).
    float FlySpeed() const
    {
        const float gone = (m_progress - kStands) / (kFills - kStands);
        return Printing() && m_seconds > 0.0f && gone > 0.0f && gone < 1.0f ? kFlies * 3.0f * gone * gone / ((kFills - kStands) * m_seconds) : 0.0f;
    }

    /// What the composite paints of the print (shaders/ripple.hlsl), each 0 .. 1.
    struct Light
    {
        float flash;     ///< of the shutter
        float developed; ///< how far the picture has come up on the paper; its light falls on what is round it
        float rush;      ///< how fast that rushes past
        float dazzle;    ///< the day is too bright for an eye out of the night
    };
    Light PrintLight() const
    {
        const float rush = Smooth(kStands, kFills, m_progress);
        return {1.0f - Smooth(0.0f, 0.06f, m_progress), Smooth(kOpen - 0.02f, 0.38f, m_progress), rush, Smooth(0.35f, 1.0f, Opened()) * (1.0f - Smooth(kFills, 1.0f, m_progress))};
    }

    /// How much of the world is heard, 0 .. 1 (sound::Sound::SetOpen): nothing while it stands still, the photo faintly once its print is open, and
    /// all of it as the eye comes through. On the way back the day goes silent before the rain begins.
    float Heard() const
    {
        if (!m_moving || m_seconds <= 0.0f)
        {
            return 1.0f;
        }
        return Printing() ? std::max(OuterPace(), 0.40f * PrintLight().developed + 0.60f * Opened()) : std::max(1.0f - Smooth(0.0f, 0.25f, m_progress), TargetPace());
    }

    static float Smooth(float from, float to, float at)
    {
        const float x = std::clamp((at - from) / (to - from), 0.0f, 1.0f);
        return x * x * (3.0f - 2.0f * x);
    }

  private:
    bool Printing() const
    {
        return m_moving && m_shape == Shape::Print;
    }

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

/// How high the picture of the print stands, in screen heights. WHY smaller than the finder's square: the still storm round it is half of the sight.
inline constexpr float kPrintStands = 0.64f; // TUNE: 0.5 .. 0.7

/// The print that is `opened` (LayerRipple::Opened) of the way from its size as it stands, `stands` high, to the whole screen. Its paper
/// is a part of the picture's size, so it grows with it as a thing that comes nearer does.
inline PrintSquare PrintAt(float opened, float stands, float aspect)
{
    constexpr float kEdge = 0.075f; // TUNE: 0.05 .. 0.12
    constexpr float kFoot = 0.2f;   // TUNE: 0.15 .. 0.25: as an instant photo has it; the finder's square leaves 0.28 below it
    const float from = 0.5f * stands;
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
