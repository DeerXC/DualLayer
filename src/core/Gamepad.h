// Gamepad.h - a game controller as the game reads it (docs/DESIGN.md 10.6): its buttons become the keys of the keyboard, its sticks a
// direction to walk and a turn of the view.
// Keys:    KeysOf says which virtual keys the held buttons stand for, by what is on the screen (Use). app/Input.h IsDown answers for them
//          as for the keyboard, so no rule of play learns of the pad. Rejected: a second set of questions beside the keyboard's, because
//          each new action would have to be written twice and one would be forgotten.
// Sticks:  the dead zone is round and the rest is spread over 0 .. 1 again, so a slow push begins at nothing. Rejected: a dead zone for
//          each axis, which pulls a slanting way on to the axes.
// Release: a button held while the screen changes counts for nothing until it was let go (Reader): B that closes the notebook does not
//          also begin the way back to the night.
// Names:   Say(key) is the cap a prompt shows: the keyboard's, or the pad's while the pad was the last to be touched.
// Plain C++, no Windows: XInput is asked in app/TownSessionPad.cpp (tests/test_gamepad.cpp).
#pragma once

#include "core/Text.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <initializer_list>
#include <iterator>
#include <string>

namespace dl::pad
{

/// The buttons, as XInput numbers them (XINPUT_GAMEPAD_*); the triggers have none there and get the two free bits.
enum Button : std::uint32_t
{
    kUp = 0x0001,
    kDown = 0x0002,
    kLeft = 0x0004,
    kRight = 0x0008,
    kStart = 0x0010,
    kView = 0x0020,
    kL3 = 0x0040,
    kR3 = 0x0080,
    kLB = 0x0100,
    kRB = 0x0200,
    kLT = 0x0400,
    kRT = 0x0800,
    kA = 0x1000,
    kB = 0x2000,
    kX = 0x4000,
    kY = 0x8000,
};

struct Stick
{
    float x = 0.0f; ///< -1 .. 1, + to the right
    float y = 0.0f; ///< -1 .. 1, + up
};

struct State
{
    std::uint32_t buttons = 0;
    Stick left;
    Stick right;
};

inline constexpr float kDeadLeft = 0.24f;     ///< of a stick's way: a worn stick rests as far out. TUNE: 0.15 .. 0.3
inline constexpr float kDeadRight = 0.20f;    ///< TUNE
inline constexpr float kTriggerDown = 0.35f;  ///< of a trigger's way. TUNE
inline constexpr float kStroll = 0.6f;        ///< a stick pushed less walks, more jogs. TUNE
inline constexpr float kStickAsKey = 0.5f;    ///< the left stick in a menu counts as a key from here. TUNE
inline constexpr float kTurnSpeed = 2.8f;     ///< UNITS: radians a second, the right stick all the way out. TUNE: 2 .. 4
inline constexpr float kTiltSpeed = 1.7f;     ///< UNITS: radians a second, up and down. TUNE
inline constexpr float kAimPart = 0.4f;       ///< of both while the camera is raised: a photo is lined up slowly. TUNE

inline float Length(const Stick& s)
{
    return std::sqrt(s.x * s.x + s.y * s.y);
}

/// `raw` without its dead zone, no longer than 1.
inline Stick Live(const Stick& raw, float dead)
{
    const float length = Length(raw);
    if (!(length > dead)) // a NaN too
    {
        return {};
    }
    const float part = std::min((length - dead) / (1.0f - dead), 1.0f) / length;
    return {raw.x * part, raw.y * part};
}

/// The turn of the view for one frame, UNITS: radians (x: to the right, y: up). The square of the push: fine near the middle, quick at the rim.
inline Stick Turn(const Stick& right, float dt, bool aiming)
{
    const float push = Length(right);
    const float part = push * dt * (aiming ? kAimPart : 1.0f);
    return {right.x * part * kTurnSpeed, right.y * part * kTiltSpeed};
}

/// What is on the screen, for the meaning of the buttons.
enum class Use
{
    Play,   ///< she walks
    Choose, ///< a menu, or the photos in the hand
    Book,   ///< the notebook
};

// virtual-key codes (winuser.h); the letters are their own
inline constexpr int kKeyLeftMouse = 0x01, kKeyRightMouse = 0x02, kKeyTab = 0x09, kKeyShift = 0x10, kKeyEscape = 0x1B, kKeySpace = 0x20,
                     kKeyNearer = 0x21, kKeyFarther = 0x22, kKeyLeft = 0x25, kKeyUp = 0x26, kKeyRight = 0x27, kKeyDown = 0x28;

struct Row
{
    std::uint32_t button;
    int key;
};
inline constexpr Row kAlways[] = {{kA, 'E'}, {kY, 'Q'}, {kView, 'M'}, {kStart, kKeyEscape}, {kR3, 'R'}, {kX, kKeySpace}};
inline constexpr Row kPlaying[] = {{kB, kKeyTab}, {kLT, kKeyRightMouse}, {kRT, kKeyLeftMouse}};
inline constexpr Row kChoosing[] = {{kB, kKeyEscape}, {kLB, 'A'}, {kRB, 'D'}, {kLeft, 'A'}, {kRight, 'D'}, {kUp, 'W'}, {kDown, 'S'}};
inline constexpr Row kReading[] = {{kB, kKeyEscape}, {kLB, 'A'}, {kRB, 'D'}, {kLeft, kKeyLeft}, {kRight, kKeyRight}, {kUp, kKeyUp},
                                   {kDown, kKeyDown}, {kX, 'T'}, {kRT, kKeyNearer}, {kLT, kKeyFarther}};

/// `down[256]`: the keys the held buttons stand for.
inline void KeysOf(std::uint32_t buttons, Use use, bool (&down)[256])
{
    std::fill(std::begin(down), std::end(down), false);
    const auto add = [&](const Row* from, const Row* to)
    {
        for (const Row* r = from; r != to; ++r)
        {
            down[r->key] = down[r->key] || (buttons & r->button) != 0;
        }
    };
    add(std::begin(kAlways), std::end(kAlways));
    switch (use)
    {
    case Use::Play:
        add(std::begin(kPlaying), std::end(kPlaying));
        break;
    case Use::Choose:
        add(std::begin(kChoosing), std::end(kChoosing));
        break;
    case Use::Book:
        add(std::begin(kReading), std::end(kReading));
        break;
    }
}

/// The pad from frame to frame.
class Reader
{
  public:
    /// One frame on. `now`: the raw pad, all 0 without one or behind another window.
    void Update(const State& now, Use use)
    {
        m_left = Live(now.left, kDeadLeft);
        m_right = Live(now.right, kDeadRight);
        std::uint32_t buttons = now.buttons;
        if (use != Use::Play) // the left stick chooses as the cross of buttons does
        {
            buttons |= (m_left.x < -kStickAsKey ? kLeft : 0u) | (m_left.x > kStickAsKey ? kRight : 0u) | (m_left.y > kStickAsKey ? kUp : 0u) |
                       (m_left.y < -kStickAsKey ? kDown : 0u);
        }
        m_touched = buttons != 0 || Length(m_left) > 0.0f || Length(m_right) > 0.0f;
        if (use != m_use)
        {
            m_stale = buttons;
            m_use = use;
            m_sprint = false;
        }
        m_stale &= buttons;
        buttons &= ~m_stale;
        // a press of the left stick runs until the stick is back: held down it tires the thumb
        m_sprint = use == Use::Play && Length(m_left) > 0.0f && (m_sprint || (buttons & kL3) != 0);
        m_pressed = buttons & ~m_buttons;
        m_buttons = buttons;
        KeysOf(buttons, use, m_down);
        m_down[kKeyShift] = m_sprint;
    }

    const bool (&Keys() const)[256]
    {
        return m_down;
    }
    /// Went down in this frame.
    bool Pressed(Button b) const
    {
        return (m_pressed & b) != 0;
    }
    /// Touched in this frame.
    bool Touched() const
    {
        return m_touched;
    }
    Stick Walk() const
    {
        return m_use == Use::Play ? m_left : Stick{};
    }
    Stick Look() const
    {
        return m_right;
    }

  private:
    Use m_use = Use::Play;
    std::uint32_t m_buttons = 0;
    std::uint32_t m_pressed = 0;
    std::uint32_t m_stale = 0; ///< held since before the screen changed
    bool m_down[256] = {};
    bool m_sprint = false;
    bool m_touched = false;
    Stick m_left;
    Stick m_right;
};

/// A key as the prompts name it (rows of data/text_ja.tsv) and the button that does the same.
struct Name
{
    const char* key;
    const char* button;
};
inline constexpr Name kNames[] = {
    {"E", "A"},
    {"Q", "Y"},
    {"M", "View"},
    {"R", "R3"},
    {"T", "X"},
    {"C", "R3"},
    {"+", "RT"},
    {"-", "LT"},
    {"A D", "LB RB"},
    {"W A S D", "LEFT STICK"},
    {"MOUSE", "RIGHT STICK"},
    {"ARROWS", "D-PAD"},
    {"WHEEL", "D-PAD"},
    {"CLICK", "X"},
    {"SPACE", "X"},
    {"Shift", "L3"},
    {"Ctrl", "LEFT STICK, LIGHTLY"},
    {"Esc", "B"},
    {"HOLD E", "HOLD A"},
    {"HOLD TAB", "HOLD B"},
    {"HOLD RIGHT BUTTON", "HOLD LT"},
    {"LEFT BUTTON", "RT"},
};

/// The prompts name the pad's buttons. WHY behind a function: no file-level globals, as the text (core/Text.h Lines).
inline bool& Named()
{
    static bool named = false;
    return named;
}

/// The cap of `key` in the language of the screen.
inline const char* Say(const char* key)
{
    if (Named())
    {
        const std::string asked = key;
        for (const Name& n : kNames)
        {
            if (asked == n.key)
            {
                return text::Say(n.button);
            }
        }
    }
    return text::Say(key);
}

} // namespace dl::pad
