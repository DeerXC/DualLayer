// test_viewfinder.cpp - from the night into a photo and back (src/scene/PhotoSpots.h, Viewfinder.h, ScenePlay.h;
// data/photos.tsv; no window, no GPU).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_viewfinder.cpp src/core/Config.cpp -o test_viewfinder
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only viewfinder
// What is checked:
//   1. the table: a placed and an unplaced spot read (degrees to radians); each fault refused with its line, and the
//      spots of before kept; the real file loads, N1 is placed and enters noon, every back has its glyphs
//   2. the camera: it rises in its time and falls again, and not while it is not allowed; nothing shows before it is up
//   3. the overlay: nothing out of reach or turned away, stronger the nearer and the straighter, never a jump at the
//      edge, whole at the match; the stronger of two photos; none of the moment she is in, none unplaced
//   4. the shutter: nothing without a match, the photo at one; the camera then stays down until the key is let go
//   5. the settings: read, held to their ranges, the defaults those of config/default.ini
//   6. the way there and back: the moment, the place and the Day of an entered photo; Tab let go early does nothing,
//      held long enough it returns; she stays where she stands, or goes to where she entered when the night has no
//      room, also after a photo entered from noon; Tab in the night does nothing
//   7. the save: written on the return and read by the next game; no path, no file; a broken save is kept aside and
//      said; a save that cannot be written is said
// The files are made under build/tests/viewfinder (git ignores build/) and removed at the end.
// Returns 1 when a check fails.

#include "check.h"
#include "render/Font12.h"
#include "scene/ScenePlay.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>

namespace
{

using dl::ScenePlay;
using dl::day::Moment;
using dl::photo::PhotoSpots;
using dl::photo::Spot;
using dl::photo::Viewfinder;
using dl::photo::ViewfinderSettings;

constexpr float kStep = 1.0f / 60.0f;
constexpr float kDegree = 0.017453293f;

bool Near(float a, float b, float tolerance = 1.0e-4f)
{
    return std::fabs(a - b) <= tolerance;
}

/// A table of the ten photos: N1 at the origin looking north, N2 at (0, 0, 30) looking east, E1 at (100, 0, 0), the
/// others without a place.
std::string Table()
{
    std::string t = "# made\n";
    for (const std::string& id : dl::day::Photos())
    {
        const std::string place = id == "N1"   ? "0 0 0\t0 0"
                                  : id == "N2" ? "0 0 30\t90 0"
                                  : id == "E1" ? "100 0 0\t0 10"
                                               : "?\t?";
        t += id + "\t" + (id[0] == 'N' ? "noon" : "evening") + "\t" + place + "\tplace of " + id + "\tback of " + id + "\n";
    }
    return t;
}

/// `text` with its first `from` made `to`.
std::string With(std::string text, const std::string& from, const std::string& to)
{
    const std::size_t at = text.find(from);
    CHECK(at != std::string::npos);
    return at == std::string::npos ? text : text.replace(at, from.size(), to);
}

void TestTable()
{
    PhotoSpots p;
    std::string error;
    CHECK(p.Parse(Table(), error) && p.All().size() == 10);
    const Spot* e1 = p.Find("E1");
    CHECK(e1 != nullptr && e1->placed && e1->moment == Moment::Evening && Near(e1->stand.x, 100.0f));
    CHECK(e1 != nullptr && Near(e1->pitch, 10.0f * kDegree) && e1->back == "back of E1");
    CHECK(p.Find("N2") != nullptr && Near(p.Find("N2")->yaw, 90.0f * kDegree));
    CHECK(p.Find("N3") != nullptr && !p.Find("N3")->placed && p.Find("X1") == nullptr);
    CHECK(p.Backs().size() == 10 && p.Backs().at("N3") == "back of N3" && p.Places().at("N3") == "place of N3");

    const auto refused = [&p](const std::string& text, const char* line)
    {
        std::string why;
        return !p.Parse(text, why) && why.find(line) == 0 && p.All().size() == 10;
    };
    CHECK(refused(With(Table(), "0 0 0\t0 0", "0 0\t0 0"), "line 2:"));       // two numbers of three
    CHECK(refused(With(Table(), "0 0 0\t0 0", "0 0 zero\t0 0"), "line 2:")); // not a number
    CHECK(refused(With(Table(), "0 0 0\t0 0", "0 0 nan\t0 0"), "line 2:"));
    CHECK(refused(With(Table(), "0 0 0\t0 0", "?\t0 0"), "line 2:")); // a look without a place
    CHECK(refused(With(Table(), "0 0 0\t0 0", "0 0 0\t0 85"), "line 2:"));
    CHECK(refused(With(Table(), "N1\tnoon", "N1\tnight"), "line 2:"));
    CHECK(refused(With(Table(), "N2\tnoon", "N1\tnoon"), "line 3:")); // twice
    CHECK(refused(With(Table(), "back of N1", ""), "line 2:"));
    CHECK(refused(With(Table(), "place of N1", ""), "line 2:"));
    CHECK(refused(With(Table(), "\tback of N1", ""), "line 2:"));
    CHECK(refused(With(Table(), "E4\tevening\t?\t?\tplace of E4\tback of E4\n", ""), "the photo E4 has no row"));

    PhotoSpots real;
    CHECK(real.Load("data/photos.tsv", error));
    const Spot* n1 = real.Find("N1");
    CHECK(n1 != nullptr && n1->placed && n1->moment == Moment::Noon);
    for (const Spot& s : real.All())
    {
        for (const char* at = s.back.c_str(); *at != 0;)
        {
            CHECK(&dl::font12::Find(dl::font12::Next(at)) != &dl::font12::kBox); // python tools/font/bake.py
        }
    }
}

Viewfinder::Input At(float x, float z, float yawDegrees, bool raise = true)
{
    Viewfinder::Input in;
    in.dt = kStep;
    in.raiseHeld = raise;
    in.allowed = true;
    in.feet = {x, 0.0f, z};
    in.yaw = yawDegrees * kDegree;
    return in;
}

/// The camera held at `in` for `seconds`.
void Hold(Viewfinder& v, const Viewfinder::Input& in, const PhotoSpots& p, float seconds = 0.5f)
{
    for (float t = 0.0f; t < seconds; t += kStep)
    {
        v.Update(in, p);
    }
}

void TestCamera()
{
    PhotoSpots p;
    std::string error;
    CHECK(p.Parse(Table(), error));
    Viewfinder v;
    v.Update(At(0, 0, 0), p);
    CHECK(v.Reach() > 0.0f && v.Raised() == 0.0f); // the hand goes back for it first, the view waits
    while (v.Reach() < 0.6f)
    {
        v.Update(At(0, 0, 0), p);
    }
    CHECK(v.Raised() > 0.0f && v.Raised() < 1.0f && v.Shown() == nullptr && !v.Matched()); // on its way
    Hold(v, At(0, 0, 0), p);
    CHECK(v.Raised() == 1.0f && v.Matched());
    Hold(v, At(0, 0, 0, false), p);
    CHECK(v.Raised() == 0.0f && v.Shown() == nullptr && !v.Matched());
    Viewfinder::Input busy = At(0, 0, 0);
    busy.allowed = false;
    Hold(v, busy, p);
    CHECK(v.Raised() == 0.0f);
}

void TestOverlay()
{
    PhotoSpots p;
    std::string error;
    CHECK(p.Parse(Table(), error));
    const ViewfinderSettings s;
    const auto opacity = [&p](float x, float z, float yaw)
    {
        Viewfinder v;
        Hold(v, At(x, z, yaw), p);
        return v.Opacity();
    };
    CHECK(opacity(0, -s.reach - 0.1f, 0) == 0.0f && opacity(0, 0, s.turnReach + 1.0f) == 0.0f);
    CHECK(Near(opacity(0, 0, 0), s.opacity));
    float before = 0.0f;
    float widest = 0.0f;
    for (float d = s.reach + 1.0f; d >= 0.0f; d -= 0.1f) // walking onto the spot from the south
    {
        const float now = opacity(0, -d, 0);
        CHECK(now >= before);
        widest = std::max(widest, now - before);
        before = now;
    }
    CHECK(widest < 0.02f); // no jump
    CHECK(opacity(0, -8, 0) > opacity(0, -8, 15) && opacity(0, -8, 15) > opacity(0, -8, 30));

    Viewfinder v;
    Hold(v, At(0, 0.0f, 0), p);
    CHECK(v.Shown() == p.Find("N1"));
    Hold(v, At(0, 29.0f, 88), p); // beside N2, along its view
    CHECK(v.Shown() == p.Find("N2") && v.Matched());
    Hold(v, At(0, 8.0f, 45), p); // between both, 45 degrees off either: out of the turn's reach
    CHECK(v.Shown() == nullptr);
    Viewfinder::Input noon = At(0, 0, 0);
    noon.moment = Moment::Noon;
    Hold(v, noon, p);
    CHECK(v.Shown() == nullptr && v.Raised() == 1.0f); // she is at noon already
}

void TestShutter()
{
    PhotoSpots p;
    std::string error;
    CHECK(p.Parse(Table(), error));
    const ViewfinderSettings s;
    Viewfinder v;
    Viewfinder::Input off = At(0, -s.matchDistance - 0.2f, 0);
    Hold(v, off, p);
    off.shutterPressed = true;
    CHECK(v.Opacity() > 0.0f && !v.Matched() && v.Update(off, p) == nullptr);
    Viewfinder::Input on = At(0, -s.matchDistance + 0.1f, s.matchTurn - 0.5f);
    Hold(v, on, p);
    CHECK(v.Matched() && v.Update(on, p) == nullptr); // no shutter, no photo
    on.shutterPressed = true;
    CHECK(v.Update(on, p) == p.Find("N1"));
    CHECK(v.Update(on, p) == nullptr); // once
    Hold(v, At(0, 0, 0), p);
    CHECK(v.Raised() == 0.0f); // the key is still held: it stays down
    v.Update(At(0, 0, 0, false), p);
    Hold(v, At(0, 0, 0), p);
    CHECK(v.Raised() == 1.0f);
    // steeply down, a turn of the yaw is a small turn of the view
    CHECK(dl::photo::TurnBetween(0.0f, -80.0f * kDegree, 30.0f * kDegree, -80.0f * kDegree) < 6.0f);
    CHECK(Near(dl::photo::TurnBetween(179.0f * kDegree, 0.0f, -179.0f * kDegree, 0.0f), 2.0f, 0.01f));
}

void TestSettings()
{
    dl::Config wild;
    wild.ParseString("[viewfinder]\nraise_seconds = -1\nreach = 1\nmatch_distance = 99\nmatch_turn = 0\nturn_reach = 0\nopacity = 7\n");
    const ViewfinderSettings held = dl::photo::ReadViewfinder(wild);
    CHECK(held.raiseSeconds == 0.0f && held.matchDistance == 5.0f && held.matchTurn == 1.0f && held.opacity == 1.0f);
    CHECK(held.reach > held.matchDistance && held.turnReach > held.matchTurn);
    dl::Config file;
    file.LoadFile("config/default.ini");
    const ViewfinderSettings d;
    const ViewfinderSettings r = dl::photo::ReadViewfinder(file);
    CHECK(file.Has("viewfinder", "reach") && r.reach == d.reach && r.turnReach == d.turnReach);
    CHECK(r.raiseSeconds == d.raiseSeconds && r.matchDistance == d.matchDistance);
    CHECK(r.matchTurn == d.matchTurn && r.opacity == d.opacity);
}

/// One frame of play at `camera`, with Tab held or not, in a night that has room or not.
ScenePlay::Output Play(ScenePlay& play, const Viewfinder::Input& camera, bool tab = false, bool room = true)
{
    ScenePlay::Input in;
    in.camera = camera;
    in.returnHeld = tab;
    in.fitsNight = [room] { return room; };
    return play.Update(in);
}

/// The camera raised at `camera`, the shutter pressed, the key let go: what the shutter's frame gave.
ScenePlay::Output Shoot(ScenePlay& play, Viewfinder::Input camera)
{
    for (int i = 0; i < 30; ++i)
    {
        CHECK(!Play(play, camera).go);
    }
    camera.shutterPressed = true;
    const ScenePlay::Output out = Play(play, camera);
    camera.shutterPressed = false;
    camera.raiseHeld = false;
    Play(play, camera);
    return out;
}

/// Tab held at `camera` until the return; the last frame's output.
ScenePlay::Output Return(ScenePlay& play, const Viewfinder::Input& camera, bool room = true)
{
    ScenePlay::Output out;
    for (int i = 0; i < 70 && !out.go; ++i)
    {
        out = Play(play, camera, true, room);
    }
    return out;
}

void TestThereAndBack()
{
    ScenePlay play;
    std::string error;
    CHECK(play.Spots().Parse(Table(), error) && play.Moment() == Moment::Night);
    CHECK(!Return(play, At(5, 5, 0, false)).go && play.Returning() == 0.0f); // it is the night already

    const ScenePlay::Output in = Shoot(play, At(0.5f, 0.5f, 3));
    CHECK(in.go && in.to == Moment::Noon && in.place && in.at.feet.x == 0.0f && in.at.yaw == 0.0f);
    CHECK(play.Moment() == Moment::Noon && play.Progress().Entered("N1") && !play.Progress().Entered("N2"));

    const Viewfinder::Input away = At(50, 50, 0, false);
    for (int i = 0; i < 40; ++i)
    {
        CHECK(!Play(play, away, true).go);
    }
    CHECK(play.Returning() > 0.5f && !Play(play, away, false).go && play.Returning() == 0.0f); // let go early
    const ScenePlay::Output stay = Return(play, away);
    CHECK(stay.go && stay.to == Moment::Night && !stay.place && play.Moment() == Moment::Night);

    // into noon, from there into an evening's photo, and back where the night has no room
    CHECK(Shoot(play, At(0.5f, 0.5f, 3)).go);
    Viewfinder::Input atE1 = At(100, 0, 0);
    atE1.pitch = 10.0f * kDegree;
    CHECK(Shoot(play, atE1).to == Moment::Evening && play.Progress().Entered("E1"));
    const ScenePlay::Output moved = Return(play, away, false);
    CHECK(moved.go && moved.place && moved.at.feet.x == 0.5f && moved.at.feet.z == 0.5f); // where the night was left
}

void TestLessons()
{
    using Lesson = ScenePlay::Lesson;
    ScenePlay play;
    std::string error;
    CHECK(play.Spots().Parse(Table(), error) && play.Teaching() == Lesson::Raise);
    Viewfinder::Input camera = At(0, 0, 90);
    for (int i = 0; i < 30; ++i)
    {
        Play(play, camera);
    }
    CHECK(play.Teaching() == Lesson::None); // raised, no photo near this view: the finder hints at nothing
    Play(play, At(0, 0, 20));
    CHECK(play.Teaching() == Lesson::LineUp); // it shows, and 20 degrees are left to turn
    CHECK(!Play(play, At(0, 0, 0)).go && play.Teaching() == Lesson::Shutter);
    CHECK(Shoot(play, At(0, 0, 0)).go && play.Teaching() == Lesson::None); // first she looks around
    {
        ScenePlay hung;
        CHECK(hung.Spots().Parse(Table(), error));
        Play(hung, At(0, 0, 0));
        CHECK(Shoot(hung, At(0, 0, 0)).go && hung.Progress().Move("door_lantern", Moment::Noon, "eaves") && hung.Teaching() == Lesson::Return);
    }
    for (float t = 0.0f; t < ScenePlay::kLookAround; t += camera.dt)
    {
        Play(play, At(0, 0, 90));
    }
    CHECK(play.Teaching() == Lesson::Return);
    CHECK(Return(play, At(0, 0, 0, false)).go && play.Teaching() == Lesson::None);
    Play(play, At(0, 0, 0));
    CHECK(play.Teaching() == Lesson::None); // each is explained once

    // the second photo she has to find: from the known fact on, near its spot alone, and until it is entered
    Viewfinder::Input down = At(0, 28, 90);
    down.raiseHeld = false;
    for (int i = 0; i < 60; ++i)
    {
        Play(play, down);
    }
    CHECK(play.Teaching() == Lesson::None);
    CHECK(play.Progress().Learn(ScenePlay::kSecondPhoto) && play.Teaching() == Lesson::Raise);
    Play(play, At(0, 15, 90));
    CHECK(play.Teaching() == Lesson::None);
    for (int i = 0; i < 30; ++i)
    {
        Play(play, At(0, 26, 90));
    }
    CHECK(play.Teaching() == Lesson::Step); // it shows, and she is four metres off
    Play(play, At(0, 30, 70));
    CHECK(play.Teaching() == Lesson::LineUp);
    CHECK(Shoot(play, At(0, 30, 90)).go && Return(play, At(0, 30, 90)).go && play.Progress().Entered("N2"));
    Play(play, At(0, 28, 90));
    CHECK(play.Teaching() == Lesson::None);

    // a developer's key showed the evening: Tab leads back from there, to where she stood when the night has no room
    ScenePlay other;
    CHECK(other.Spots().Parse(Table(), error));
    other.Follow(Moment::Evening, {{7, 1, 7}, 0.0f, 0.0f});
    CHECK(other.Moment() == Moment::Evening);
    const ScenePlay::Output back = Return(other, At(9, 9, 0, false), false);
    CHECK(back.go && back.to == Moment::Night && back.place && back.at.feet.x == 7.0f);
}

void TestSave()
{
    const std::filesystem::path folder = "build/tests/viewfinder";
    std::error_code ignored;
    std::filesystem::remove_all(folder, ignored);
    const std::filesystem::path path = folder / "deep" / "save.txt";
    std::string error;
    {
        ScenePlay play;
        CHECK(play.Spots().Parse(Table(), error) && play.OpenSave(path, error)); // none yet: a new game
        CHECK(Shoot(play, At(0, 0, 0)).go && !std::filesystem::exists(path)); // not before the return
        const ScenePlay::Output back = Return(play, At(0, 0, 0, false));
        CHECK(back.go && back.error.empty() && std::filesystem::exists(path));
    }
    {
        ScenePlay play;
        CHECK(play.OpenSave(path, error) && play.Progress().Entered("N1") && play.Moment() == Moment::Night);
        CHECK(play.Teaching() == ScenePlay::Lesson::None);
    }
    {
        std::ofstream(path, std::ios::binary) << "[day]\nversion = 1\n"; // cut short
        ScenePlay play;
        CHECK(!play.OpenSave(path, error) && !error.empty() && !play.Progress().Entered("N1"));
        CHECK(std::filesystem::exists(folder / "deep" / "save.txt.bad"));
        std::filesystem::remove(folder / "deep" / "save.txt.bad");
        ScenePlay fresh; // a new game chosen over it keeps it too
        CHECK(!fresh.SaveTo(path, error) && std::filesystem::exists(folder / "deep" / "save.txt.bad"));
    }
    {
        ScenePlay play; // left inside a photo: what was done there is saved, in the first one too
        std::filesystem::remove(path);
        CHECK(play.Spots().Parse(Table(), error) && play.OpenSave(path, error));
        CHECK(play.Leave() && !std::filesystem::exists(path));
        CHECK(Shoot(play, At(0, 0, 0)).go && Return(play, At(0, 0, 0, false)).go && Shoot(play, At(0, 0, 0)).go);
        play.Progress().Learn("radio_noise");
        CHECK(play.Moment() == Moment::Noon && play.Leave() && play.Moment() == Moment::Night);
        dl::day::Day left;
        CHECK(left.LoadFile(path, error) && left.Knows("radio_noise"));
    }
    {
        ScenePlay fresh; // a new game beside an old save: the save is not read, and stays until the first return
        CHECK(fresh.SaveTo(path, error));
        CHECK(!fresh.Progress().Knows("radio_noise") && fresh.Leave() && std::filesystem::exists(path));
        dl::day::Day old;
        CHECK(old.LoadFile(path, error) && old.Knows("radio_noise"));
        CHECK(fresh.Spots().Parse(Table(), error) && Shoot(fresh, At(0, 0, 0)).go && Return(fresh, At(0, 0, 0, false)).go);
        CHECK(old.LoadFile(path, error) && !old.Knows("radio_noise"));
        ScenePlay chapter; // a chapter: read from its file, written nowhere
        CHECK(chapter.OpenSave(path, error) && chapter.Returned());
        CHECK(chapter.SaveTo({}, error));
        chapter.Progress().Learn("aerial_bent");
        CHECK(chapter.Leave() && old.LoadFile(path, error) && !old.Knows("aerial_bent"));
    }
    {
        ScenePlay play; // the save's folder is a file: it cannot be written
        std::ofstream(folder / "file") << "x";
        CHECK(play.Spots().Parse(Table(), error) && play.OpenSave(folder / "file" / "save.txt", error));
        CHECK(Shoot(play, At(0, 0, 0)).go && !Return(play, At(0, 0, 0, false)).error.empty());
    }
    {
        ScenePlay play; // no path: nothing said, nothing written
        CHECK(play.Spots().Parse(Table(), error) && play.OpenSave({}, error));
        CHECK(Shoot(play, At(0, 0, 0)).go && Return(play, At(0, 0, 0, false)).error.empty());
    }
    std::filesystem::remove_all(folder, ignored);
}

} // namespace

int main()
{
    TestTable();
    TestCamera();
    TestOverlay();
    TestShutter();
    TestSettings();
    TestThereAndBack();
    TestLessons();
    TestSave();
    std::printf("viewfinder: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
