// Input.h - the keyboard as the game reads it: polled every frame, with the edge of a press found by the caller's own
// memory.
// Focus:   every function takes `focused` or is called only when the window is in front, so that a key pressed in
//          another program never moves the body.
// Windows: this is the only place of the game loop that asks Windows for a key; the controller is asked in app/TownSessionPad.cpp.
// Played:  in a played run (--play, app/Script.h) the keys come from the script instead (SetPlayed, SetPlayedKey) and
//          the keyboard of Windows is not read at all: a key typed by the person at the computer never reaches it.
#pragma once

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include "scene/Camera.h"

#include <algorithm>
#include <iterator>

namespace dl::input
{

/// The keys of a played run: on, and which of the 256 virtual keys are down (TownSession sets them from the script).
struct Played
{
    bool on = false;
    bool down[256] = {};
};

/// WHY behind a function: no file-level globals, as the state of the log (core/Log.cpp).
inline Played& PlayedKeys()
{
    static Played played;
    return played;
}

/// A played run reads its keys from the script from now on; none is down yet, whatever the run before it held.
inline void SetPlayed()
{
    PlayedKeys() = Played{true, {}};
}

/// In a played run: the key goes down or comes up.
inline void SetPlayedKey(int virtualKey, bool down)
{
    if (virtualKey > 0 && virtualKey < 256)
    {
        PlayedKeys().down[virtualKey] = down;
    }
}

/// The keys that the held buttons of the controller stand for (core/Gamepad.h), set once a frame (app/TownSessionPad.cpp).
inline bool* PadKeys()
{
    static bool down[256] = {};
    return down;
}
inline void SetPadKeys(const bool (&down)[256])
{
    std::copy(std::begin(down), std::end(down), PadKeys());
}

/// One of the keys and buttons of play is down on the keyboard or the mouse itself: the prompts name them again.
inline bool KeyboardTouched()
{
    for (const int key : {static_cast<int>('W'), static_cast<int>('A'), static_cast<int>('S'), static_cast<int>('D'), static_cast<int>('E'),
                          static_cast<int>('Q'), static_cast<int>('M'), VK_SPACE, VK_RETURN, VK_ESCAPE, VK_TAB, VK_UP, VK_DOWN, VK_LBUTTON, VK_RBUTTON})
    {
        if (PlayedKeys().on ? PlayedKeys().down[key] : (GetAsyncKeyState(key) & 0x8000) != 0)
        {
            return true;
        }
    }
    return false;
}

/// True while the key, or the button of the controller that stands for it, is held down right now.
inline bool IsDown(int virtualKey)
{
    if (virtualKey > 0 && virtualKey < 256 && PadKeys()[virtualKey])
    {
        return true;
    }
    if (const Played& played = PlayedKeys(); played.on)
    {
        return virtualKey > 0 && virtualKey < 256 && played.down[virtualKey];
    }
    // WHY: GetAsyncKeyState reads the physical buttons of the mouse, the messages of the window the buttons as the person
    // set them in Windows; a mouse for the left hand would raise the camera with the button that presses the shutter
    if ((virtualKey == VK_LBUTTON || virtualKey == VK_RBUTTON) && GetSystemMetrics(SM_SWAPBUTTON) != 0)
    {
        virtualKey = virtualKey == VK_LBUTTON ? VK_RBUTTON : VK_LBUTTON;
    }
    return (GetAsyncKeyState(virtualKey) & 0x8000) != 0;
}

/// True once per press of a key (a key held down counts once). `wasDown` remembers the last frame.
inline bool PressedOnce(int virtualKey, bool& wasDown, bool focused)
{
    const bool down = focused && IsDown(virtualKey);
    const bool pressed = down && !wasDown;
    wasDown = down;
    return pressed;
}

/// How much faster Shift makes the flying camera (debug fly and noclip; walking has its own sprint).
inline constexpr float kFlyBoost = 4.0f;

/// Reads the keyboard: W/S forward/back, D/A right/left, E or Space / Q up/down, Shift boosts, arrow keys turn. Each value is -1, 0
/// or +1 (boost: 1 or kFlyBoost).
inline CameraInput ReadCameraKeys()
{
    CameraInput input;
    input.moveForward = (IsDown('W') ? 1.0f : 0.0f) - (IsDown('S') ? 1.0f : 0.0f);
    input.moveRight = (IsDown('D') ? 1.0f : 0.0f) - (IsDown('A') ? 1.0f : 0.0f);
    input.moveUp = ((IsDown('E') || IsDown(VK_SPACE)) ? 1.0f : 0.0f) - (IsDown('Q') ? 1.0f : 0.0f);
    input.boost = IsDown(VK_SHIFT) ? kFlyBoost : 1.0f;
    input.lookRight = (IsDown(VK_RIGHT) ? 1.0f : 0.0f) - (IsDown(VK_LEFT) ? 1.0f : 0.0f);
    input.lookUp = (IsDown(VK_UP) ? 1.0f : 0.0f) - (IsDown(VK_DOWN) ? 1.0f : 0.0f);
    return input;
}

} // namespace dl::input
