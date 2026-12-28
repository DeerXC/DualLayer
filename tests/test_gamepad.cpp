// test_gamepad.cpp - the controller (core/Gamepad.h): the dead zone, what the buttons stand for on each screen, a button held as the screen
// changes, the run, and the caps of the prompts.
#include "check.h"
#include "core/Gamepad.h"
#include "render/MenuScreen.h"
#include "scene/Prompts.h"

#include <cmath>
#include <cstdio>
#include <string>

namespace
{

using namespace dl::pad;

State Held(std::uint32_t buttons, Stick left = {}, Stick right = {})
{
    return {buttons, left, right};
}

void TestSticks()
{
    CHECK(Length(Live({0.1f, 0.1f}, kDeadLeft)) == 0.0f && Length(Live({std::nanf(""), 0.0f}, kDeadLeft)) == 0.0f);
    CHECK(Length(Live({kDeadLeft + 0.01f, 0.0f}, kDeadLeft)) < 0.05f); // it begins at nothing
    CHECK(std::fabs(Length(Live({1.0f, 0.0f}, kDeadLeft)) - 1.0f) < 1e-5f && Length(Live({1.0f, 1.0f}, kDeadLeft)) < 1.0001f);
    const Stick slant = Live({0.6f, 0.2f}, kDeadLeft); // its direction stays, though y alone would be in a dead zone of its own
    CHECK(std::fabs(slant.y / slant.x - 1.0f / 3.0f) < 1e-4f);
    const Stick whole = Turn({1.0f, 0.0f}, 0.1f, false);
    const Stick half = Turn({0.5f, 0.0f}, 0.1f, false);
    CHECK(std::fabs(whole.x - 0.1f * kTurnSpeed) < 1e-5f && std::fabs(half.x - 0.25f * whole.x) < 1e-5f);
    CHECK(Turn({1.0f, 0.0f}, 0.1f, true).x < whole.x && Turn({0.0f, 1.0f}, 0.1f, false).y > 0.0f);
}

void TestKeys()
{
    Reader r;
    r.Update(Held(kA | kLT), Use::Play);
    CHECK(r.Keys()['E'] && r.Keys()[kKeyRightMouse] && !r.Keys()[kKeyLeftMouse] && r.Pressed(kA) && r.Touched());
    r.Update(Held(kA | kLT), Use::Play);
    CHECK(r.Keys()['E'] && !r.Pressed(kA)); // held
    r.Update(Held(0, {0.9f, 0.0f}), Use::Play);
    CHECK(!r.Keys()['E'] && !r.Keys()['D'] && r.Walk().x > 0.8f); // she walks by the stick itself, not by keys
    r.Update({}, Use::Play);
    CHECK(!r.Touched());
    // the same in the book and in a menu
    r.Update({}, Use::Book);
    r.Update(Held(kRB, {0.9f, 0.0f}), Use::Book);
    CHECK(r.Keys()['D'] && r.Keys()[kKeyRight] && r.Walk().x == 0.0f);
    r.Update({}, Use::Choose);
    r.Update(Held(0, {0.0f, -0.9f}), Use::Choose);
    CHECK(r.Keys()['S'] && !r.Keys()['W']);
}

void TestHeldOver()
{
    Reader r;
    r.Update({}, Use::Book);
    r.Update(Held(kB), Use::Book);
    CHECK(r.Keys()[kKeyEscape] && !r.Keys()[kKeyTab]);
    r.Update(Held(kB), Use::Play); // it closed the book: not the way back
    r.Update(Held(kB), Use::Play);
    CHECK(!r.Keys()[kKeyTab] && !r.Keys()[kKeyEscape]);
    r.Update({}, Use::Play);
    r.Update(Held(kB), Use::Play);
    CHECK(r.Keys()[kKeyTab]);
}

void TestRun()
{
    Reader r;
    r.Update(Held(kL3), Use::Play);
    CHECK(!r.Keys()[kKeyShift]); // she stands
    r.Update({}, Use::Play);
    r.Update(Held(kL3, {0.0f, 1.0f}), Use::Play);
    r.Update(Held(0, {0.0f, 1.0f}), Use::Play);
    CHECK(r.Keys()[kKeyShift]); // until the stick is back
    r.Update({}, Use::Play);
    r.Update(Held(0, {0.0f, 1.0f}), Use::Play);
    CHECK(!r.Keys()[kKeyShift]);
}

/// Every key a prompt or the list of the pause names has a button.
void TestNames()
{
    const auto named = [](const char* key)
    {
        Named() = false;
        const std::string board = Say(key);
        Named() = true;
        const std::string button = Say(key);
        Named() = false;
        if (board == button)
        {
            std::printf("  no button: %s\n", key);
        }
        return board != button;
    };
    for (int k = 0; k < static_cast<int>(dl::prompt::Kind::Count); ++k)
    {
        CHECK(named(dl::prompt::TextOf(static_cast<dl::prompt::Kind>(k)).key));
    }
    for (const dl::menuscreen::KeyLine& line : dl::menuscreen::kKeys)
    {
        CHECK(named(line.key));
    }
}

} // namespace

int main()
{
    TestSticks();
    TestKeys();
    TestHeldOver();
    TestRun();
    TestNames();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
