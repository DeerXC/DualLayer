// TownSessionPad.cpp - TownSession: the game controller of a frame. XInput is asked here and nowhere else; what its buttons mean is plain
// code (core/Gamepad.h).
// Cost:   XInputGetState of a place without a controller searches the bus and takes a good part of a millisecond, so an empty place is asked
//         again only every kSearchSeconds.
// Played: a played run (app/Script.h) has the pad of its script; the one on the desk never reaches it.
#include "app/TownSession.h"

#include "app/Input.h"

#include <xinput.h>

namespace dl
{

namespace
{

constexpr float kSearchSeconds = 2.0f; // UNITS: seconds

pad::State FromWindows(const XINPUT_GAMEPAD& g)
{
    const auto part = [](SHORT v) { return std::max(static_cast<float>(v) / 32767.0f, -1.0f); };
    pad::State s;
    s.buttons = g.wButtons & ~static_cast<std::uint32_t>(pad::kLT | pad::kRT);
    s.buttons |= static_cast<float>(g.bLeftTrigger) > pad::kTriggerDown * 255.0f ? pad::kLT : 0u;
    s.buttons |= static_cast<float>(g.bRightTrigger) > pad::kTriggerDown * 255.0f ? pad::kRT : 0u;
    s.left = {part(g.sThumbLX), part(g.sThumbLY)};
    s.right = {part(g.sThumbRX), part(g.sThumbRY)};
    return s;
}

} // namespace

void TownSession::ReadPad(const Frame& frame)
{
    pad::State now;
    if (m_run.Active())
    {
        now = m_playedPad;
    }
    else
    {
        m_padSearch -= frame.dt;
        if (m_padPlace >= 0 || m_padSearch <= 0.0f)
        {
            XINPUT_STATE state{};
            const DWORD first = m_padPlace >= 0 ? static_cast<DWORD>(m_padPlace) : 0;
            const DWORD last = m_padPlace >= 0 ? first + 1 : XUSER_MAX_COUNT;
            m_padPlace = -1;
            for (DWORD place = first; place < last && m_padPlace < 0; ++place)
            {
                if (XInputGetState(place, &state) == ERROR_SUCCESS)
                {
                    m_padPlace = static_cast<int>(place);
                    now = FromWindows(state.Gamepad);
                }
            }
            m_padSearch = kSearchSeconds;
        }
    }
    const pad::Use use = m_book.IsOpen() ? pad::Use::Book : InMenu() || m_fan.OnScreen() ? pad::Use::Choose : pad::Use::Play;
    m_pad.Update(frame.focused ? now : pad::State{}, use);
    if (m_pad.Touched())
    {
        pad::Named() = true;
    }
    else if (frame.focused && input::KeyboardTouched())
    {
        pad::Named() = false;
    }
    input::SetPadKeys(m_pad.Keys());
    if (m_pad.Pressed(pad::kStart) || (use != pad::Use::Play && m_pad.Pressed(pad::kB)))
    {
        m_window.PlayEscape(); // the window has a part of its own in Esc, as for a key of the script
    }
}

} // namespace dl
