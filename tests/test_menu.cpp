// test_menu.cpp - the title menu and the pause menu without a window: the machine (src/scene/Menu.h) and its layout
// (src/render/MenuScreen.h).
// What is checked:
//   1. the title without a save, with a damaged save and with a save written by Day::SaveFile: continue offered only
//      when the save loads, the cursor passing over it otherwise
//   2. every transition: the title's five rows, the chapters (each of the four, back), the pause (each row, back), the
//      settings from the title and from the pause (back to the screen that opened them), by their row and by the key; skip
//      a row only when it is offered; the pointer picks a row and nothing outside the rows; keys with no menu shown do nothing
//   3. the volumes: stepped with left and right, set by a click, held to 0 .. 1, a volume between steps going to the
//      next step; ApplyVolumes on each change, SaveSettings on leaving after a change and not otherwise
//   4. the settings file: written and read back over other volumes, held to 0 .. 1, a key missing or not a number
//      keeping the config's, no file the config's, no .tmp left, a folder that is not there refused
//   5. [menu]: read and held to its ranges, the defaults those of config/default.ini, the camera distance's range read
//      from [camera]
//   7. the camera's distance: a bar stepped through its range one square a step, held at the ends, ApplyView on each
//      change and SaveSettings on leaving; kept in settings.ini as [camera] view_distance beside the volumes, read back
//      over the config's, held to 1 .. 8 m, the config's when missing or not a number; it starts at [camera]
//      view_distance, a distance set from elsewhere moves the bar's place and is held to its ends, and the ends never
//      meet
//   6. the layout from 800 x 600 to 3840 x 2160: every box inside the window, the rows one under the other, the cursor
//      left of its row, the bars' lit squares the volumes, the pause and the title dimmed, the name over the title's
//      rows; every point of a row and every square of a bar found again from the pointer; the drawing: continue drawn faint, the row of the cursor alone warm, every vertex on a whole pixel, nothing when no menu is shown
//   8. the arrival: the title black and empty at first, half of its name while no row is there, the rows one after the other, all
//      there at the end and the same as without the seconds; the pause whole after kPauseSeconds; the sound of a choice, of a way
//      back, of the cursor (none)
// The files are made under build/tests/menu_files (git ignores build/; build/tests/menu is the runner's own folder of
// this test, its output open while the test runs) and removed at the end. Returns 1 when a check fails.

#include "check.h"
#include "faces.h"
#include "render/MenuScreen.h"
#include "scene/Menu.h"

#include <cmath>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

namespace
{

using dl::menu::Action;
using dl::menu::Chapter;
using dl::menu::Item;
using dl::menu::Key;
using dl::menu::Menu;
using dl::menu::MenuSettings;
using dl::menu::Screen;
using dl::sound::Volumes;

const std::string kFolder = "build/tests/menu_files"; ///< every file of the test, removed at its end
const std::string kSave = kFolder + "/save.ini";

void WriteText(const std::string& path, const std::string& text)
{
    std::ofstream file(path, std::ios::binary | std::ios::trunc);
    file << text;
}

/// The item under the cursor of `m`.
Item AtCursor(const Menu& m)
{
    return m.Items()[static_cast<std::size_t>(m.Cursor())];
}

/// A menu of the test's save, the title open.
Menu Title()
{
    Menu m(kSave, Volumes{}, MenuSettings{});
    m.OpenTitle();
    return m;
}

/// Moves the cursor of `m` down to `item` (at most a screen's rows); false when it never comes.
bool CursorTo(Menu& m, Item item)
{
    for (int i = 0; i < 8 && AtCursor(m) != item; ++i)
    {
        m.Press(Key::Down);
    }
    return AtCursor(m) == item;
}

void TestContinue()
{
    std::filesystem::remove(kSave);
    // no save: continue faint, the cursor on new game, passed over both ways
    Menu none = Title();
    CHECK(none.Shown() == Screen::Title && !none.Enabled(Item::Continue) && AtCursor(none) == Item::NewGame);
    CHECK(none.SaveError().find("cannot open") == 0);
    none.Press(Key::Down);
    CHECK(AtCursor(none) == Item::Chapters);
    none.Press(Key::Up);
    CHECK(AtCursor(none) == Item::NewGame);
    none.Press(Key::Up); // round past the top to quit
    CHECK(AtCursor(none) == Item::Quit);
    none.Press(Key::Down);
    CHECK(AtCursor(none) == Item::NewGame);

    // a damaged save (cut short: no end line), and one of another version: refused, continue faint
    dl::day::Day day;
    day.Set("aerial");
    day.Learn("storm_tonight");
    day.Enter("N2");
    const std::string text = day.Save();
    WriteText(kSave, text.substr(0, text.find("end = 1")));
    Menu cut = Title();
    CHECK(!cut.Enabled(Item::Continue) && AtCursor(cut) == Item::NewGame);
    CHECK(cut.SaveError().find("cut short") != std::string::npos);
    std::string other = text;
    other.replace(other.find("version = 1"), 11, "version = 9");
    WriteText(kSave, other);
    Menu newer = Title();
    CHECK(!newer.Enabled(Item::Continue) && !newer.SaveError().empty());
    WriteText(kSave, "not a save at all\n");
    CHECK(!Title().Enabled(Item::Continue));

    // a save written by Day::SaveFile: continue offered, the cursor on it
    CHECK(day.SaveFile(kSave));
    Menu saved = Title();
    CHECK(saved.Enabled(Item::Continue) && AtCursor(saved) == Item::Continue && saved.SaveError().empty());
    CHECK(saved.Press(Key::Confirm) == Action::Continue && saved.Shown() == Screen::None);
    // the save spoilt after that: the next title refuses it
    WriteText(kSave, "[day]\nversion = 1\n");
    saved.OpenTitle();
    CHECK(!saved.Enabled(Item::Continue));
    std::filesystem::remove(kSave);
}

void TestTitle()
{
    std::filesystem::remove(kSave);
    // the rows in their order
    const std::vector<Item> title = {Item::NewGame, Item::Continue, Item::Chapters, Item::Settings, Item::Quit};
    CHECK(Title().Items() == title);
    Menu fresh = Title();
    CHECK(fresh.Press(Key::Confirm) == Action::NewGame && fresh.Shown() == Screen::None);
    CHECK(fresh.Press(Key::Confirm) == Action::None && fresh.Press(Key::Back) == Action::None); // no menu shown
    Menu quit = Title();
    CHECK(CursorTo(quit, Item::Quit) && quit.Press(Key::Confirm) == Action::Quit && quit.Shown() == Screen::None);
    // back on the title does nothing
    Menu stay = Title();
    CHECK(stay.Press(Key::Back) == Action::None && stay.Shown() == Screen::Title && AtCursor(stay) == Item::NewGame);

    // the chapters: each of the four, and back to the title with the cursor on chapters
    const Item rows[] = {Item::Opening, Item::FirstThread, Item::FreePart, Item::Finale};
    const Chapter chapters[] = {Chapter::Opening, Chapter::FirstThread, Chapter::FreePart, Chapter::Finale};
    for (int i = 0; i < 4; ++i)
    {
        Menu m = Title();
        CHECK(CursorTo(m, Item::Chapters) && m.Press(Key::Confirm) == Action::None);
        CHECK(m.Shown() == Screen::Chapters && AtCursor(m) == Item::Opening);
        CHECK(CursorTo(m, rows[i]) && m.Press(Key::Confirm) == Action::Chapter);
        CHECK(m.Shown() == Screen::None && m.ChosenChapter() == chapters[i]);
    }
    Menu back = Title();
    CursorTo(back, Item::Chapters);
    back.Press(Key::Confirm);
    back.Press(Key::Up); // round to the last row
    CHECK(AtCursor(back) == Item::Back);
    back.Press(Key::Up);
    CHECK(AtCursor(back) == Item::Finale);
    CHECK(back.Press(Key::Back) == Action::None && back.Shown() == Screen::Title && AtCursor(back) == Item::Chapters);

    // the row back does what the key does
    CursorTo(back, Item::Chapters);
    back.Press(Key::Confirm);
    CHECK(CursorTo(back, Item::Back) && back.Press(Key::Confirm) == Action::None && back.Shown() == Screen::Title);
    // the pointer picks a row, and nothing outside the rows
    Menu some = Title();
    CursorTo(some, Item::Chapters);
    some.Press(Key::Confirm);
    some.Point(1);
    CHECK(AtCursor(some) == Item::FirstThread);
    some.Point(0);
    CHECK(AtCursor(some) == Item::Opening);
    some.Point(-1);
    some.Point(99);
    CHECK(AtCursor(some) == Item::Opening);

    // the settings from the title, and back to it with the cursor on settings; nothing changed, nothing to save
    Menu set = Title();
    CHECK(CursorTo(set, Item::Settings) && set.Press(Key::Confirm) == Action::None);
    CHECK(set.Shown() == Screen::Settings && set.SettingsFrom() == Screen::Title && AtCursor(set) == Item::Master);
    CHECK(set.Press(Key::Back) == Action::None && set.Shown() == Screen::Title && AtCursor(set) == Item::Settings);
}

void TestPause()
{
    std::filesystem::remove(kSave);
    const std::vector<Item> pause = {Item::Resume, Item::Settings, Item::ToTitle, Item::Quit};
    Menu m(kSave, Volumes{}, MenuSettings{});
    CHECK(m.Shown() == Screen::None && m.Press(Key::Confirm) == Action::None); // closed at the start
    m.OpenPause();
    CHECK(m.Shown() == Screen::Pause && m.Items() == pause && AtCursor(m) == Item::Resume);
    CHECK(m.Press(Key::Confirm) == Action::Resume && m.Shown() == Screen::None);
    m.OpenPause();
    CHECK(m.Press(Key::Back) == Action::Resume && m.Shown() == Screen::None);
    m.OpenPause();
    CHECK(CursorTo(m, Item::Quit) && m.Press(Key::Confirm) == Action::Quit && m.Shown() == Screen::None);
    // the settings from the pause go back to the pause
    m.OpenPause();
    CHECK(CursorTo(m, Item::Settings) && m.Press(Key::Confirm) == Action::None);
    CHECK(m.Shown() == Screen::Settings && m.SettingsFrom() == Screen::Pause);
    CHECK(m.Press(Key::Back) == Action::None && m.Shown() == Screen::Pause && AtCursor(m) == Item::Settings);
    CHECK(CursorTo(m, Item::ToTitle) && m.Press(Key::Confirm) == Action::ToTitle && m.Shown() == Screen::None);
    // skip: only when offered, and not remembered for the next pause
    m.OpenPause(true);
    CHECK(CursorTo(m, Item::Skip) && m.Press(Key::Confirm) == Action::Skip && m.Shown() == Screen::None);
    m.OpenPause();
    CHECK(m.Items() == pause);
    std::filesystem::remove(kSave);
}

void TestVolumes()
{
    using dl::menu::StepVolume;
    // a step up and down, held to 0 .. 1, a volume between steps to the next step that way
    CHECK(std::fabs(StepVolume(0.6f, 10, true) - 0.7f) < 1e-5f);
    CHECK(std::fabs(StepVolume(0.6f, 10, false) - 0.5f) < 1e-5f);
    CHECK(std::fabs(StepVolume(0.75f, 10, true) - 0.8f) < 1e-5f);
    CHECK(std::fabs(StepVolume(0.75f, 10, false) - 0.7f) < 1e-5f);
    CHECK(StepVolume(1.0f, 10, true) == 1.0f && StepVolume(0.0f, 10, false) == 0.0f);
    CHECK(StepVolume(0.3f, 10, true) > 0.39f && StepVolume(0.3f, 10, false) < 0.21f); // 0.3 * 10 just under 3
    CHECK(StepVolume(7.0f, 10, true) == 1.0f && StepVolume(-2.0f, 10, false) == 0.0f);
    CHECK(std::fabs(StepVolume(0.5f, 4, true) - 0.75f) < 1e-5f);

    std::filesystem::remove(kSave);
    Menu m = Title();
    CursorTo(m, Item::Settings);
    m.Press(Key::Confirm);
    CHECK(m.Press(Key::Down) == Action::None && AtCursor(m) == Item::Ambience);
    CHECK(m.Press(Key::Confirm) == Action::None && m.Shown() == Screen::Settings); // confirm does nothing to a bar
    const float before = m.Volumes().ambience;
    CHECK(m.Press(Key::Right) == Action::ApplyVolumes && m.Volumes().ambience > before);
    CHECK(AtCursor(m) == Item::Ambience && m.Volumes().master == Volumes{}.master); // only the row of the cursor moves
    int ups = 0;
    while (m.Press(Key::Right) == Action::ApplyVolumes && ups < 50)
    {
        ++ups;
    }
    CHECK(m.Volumes().ambience == 1.0f && ups < 10); // held at 1
    CHECK(m.Press(Key::Right) == Action::None && m.Volumes().ambience == 1.0f);
    for (int i = 0; i < 30; ++i)
    {
        m.Press(Key::Left);
    }
    CHECK(m.Volumes().ambience == 0.0f && m.Press(Key::Left) == Action::None); // held at 0
    // a click on the bar: onto the steps
    CHECK(m.SetBar(0.42f) == Action::ApplyVolumes && std::fabs(m.Volumes().ambience - 0.4f) < 1e-5f);
    CHECK(m.SetBar(0.4f) == Action::None && m.SetBar(7.0f) == Action::ApplyVolumes && m.Volumes().ambience == 1.0f);
    m.SetBar(0.0f);
    // the row back has no bar
    CHECK(CursorTo(m, Item::Back) && m.Press(Key::Right) == Action::None && m.SetBar(0.5f) == Action::None);
    CHECK(m.Volumes().ambience == 0.0f);
    CHECK(m.Press(Key::Back) == Action::SaveSettings && m.Shown() == Screen::Title);
    // opened again and left without a change: nothing to save
    m.Press(Key::Confirm);
    CHECK(m.Shown() == Screen::Settings && m.Press(Key::Back) == Action::None);
}

void TestSettingsFile()
{
    using dl::menu::LoadSettingsFile;
    using dl::menu::ReadSettingsText;
    using dl::menu::SaveSettingsFile;
    const std::filesystem::path path = dl::menu::SettingsPath(kSave);
    CHECK(path == std::filesystem::path(kFolder) / "settings.ini");
    std::filesystem::remove(path);
    const Volumes config{0.8f, 0.6f, 0.8f, 0.9f};
    // no file (the first start): the config's
    const Volumes first = LoadSettingsFile(path, config);
    CHECK(first.master == config.master && first.effects == config.effects);
    // written and read back over other volumes
    const Volumes chosen{0.5f, 0.2f, 1.0f, 0.0f};
    CHECK(SaveSettingsFile(path, chosen, 3.0f, {}) && !std::filesystem::exists(path.string() + ".tmp"));
    const Volumes read = LoadSettingsFile(path, config);
    CHECK(read.master == 0.5f && read.ambience == 0.2f && read.music == 1.0f && read.effects == 0.0f);
    // written over an older file
    CHECK(SaveSettingsFile(path, config, 3.0f, {}) && LoadSettingsFile(path, chosen).ambience == 0.6f);
    // held to 0 .. 1; a key missing or not a number keeps the config's
    const Volumes held = ReadSettingsText("[sound]\nmaster = 3\nambience = -1\nmusic = loud\neffects = nan\n", config);
    CHECK(held.master == 1.0f && held.ambience == 0.0f && held.music == config.music && held.effects == config.effects);
    const Volumes some = ReadSettingsText("[sound]\nmusic = 0.3\n", config);
    CHECK(some.music == 0.3f && some.master == config.master && some.ambience == config.ambience);
    // into a folder that is not there: false, and nothing made
    const std::filesystem::path missing = std::filesystem::path(kFolder) / "no_such_folder";
    CHECK(!SaveSettingsFile(missing / "settings.ini", chosen, 3.0f, {}) && !std::filesystem::exists(missing));
    // a menu made with the volumes read back shows them
    Menu m(kSave, LoadSettingsFile(path, chosen), MenuSettings{});
    CHECK(m.Volumes().ambience == 0.6f);
    std::filesystem::remove(path);
}

void TestViewDistance()
{
    using dl::menu::LoadViewDistance;
    using dl::menu::ReadViewDistanceText;
    using dl::menu::SaveSettingsFile;
    std::filesystem::remove(kSave);
    Menu m = Title();
    CHECK(m.ViewDistance() == 3.0f);
    CursorTo(m, Item::Settings);
    m.Press(Key::Confirm);
    CursorTo(m, Item::ViewDistance);
    // 3 m is 0.43 of 1.5 .. 5; a step up goes to the next square, 0.5 (3.25 m), one down from there 0.4 (2.9 m)
    CHECK(m.Press(Key::Right) == Action::ApplyView && std::fabs(m.ViewDistance() - 3.25f) < 1e-4f);
    CHECK(m.Press(Key::Left) == Action::ApplyView && std::fabs(m.ViewDistance() - 2.9f) < 1e-4f);
    CHECK(m.Volumes().master == Volumes{}.master); // the volumes stay
    for (int i = 0; i < 30; ++i)
    {
        m.Press(Key::Right);
    }
    CHECK(std::fabs(m.ViewDistance() - 5.0f) < 1e-4f && m.Press(Key::Right) == Action::None); // held at the far end
    for (int i = 0; i < 30; ++i)
    {
        m.Press(Key::Left);
    }
    CHECK(std::fabs(m.ViewDistance() - 1.5f) < 1e-4f && m.Press(Key::Left) == Action::None); // and the near one
    CHECK(m.Press(Key::Back) == Action::SaveSettings);
    // set from elsewhere (the wheel), the bar's place follows it (as render/MenuScreen.h draws it), held to the ends
    m.SetViewDistance(4.0f);
    const MenuSettings& s = m.Settings();
    CHECK(std::fabs(dl::menu::ViewPart(m.ViewDistance(), s.viewNear, s.viewFar) - 2.5f / 3.5f) < 1e-4f);
    m.SetViewDistance(9.0f);
    CHECK(m.ViewDistance() == s.viewFar && dl::menu::ViewPart(m.ViewDistance(), s.viewNear, s.viewFar) == 1.0f);
    // the menu starts at the config's view_distance, held to the bar
    MenuSettings start;
    start.viewStart = 4.5f;
    CHECK(Menu(kSave, Volumes{}, start).ViewDistance() == 4.5f);
    start.viewStart = 0.2f;
    CHECK(Menu(kSave, Volumes{}, start).ViewDistance() == start.viewNear);
    // the bar's ends never meet: far == near is moved follow::kMinSpan past near, so a step still moves the distance
    MenuSettings shut;
    shut.viewNear = 3.0f;
    shut.viewFar = 3.0f;
    const MenuSettings opened = dl::menu::Sanitize(shut);
    CHECK(opened.viewFar >= opened.viewNear + dl::follow::kMinSpan - 1e-6f);

    // the file: beside the volumes, read back over the config's; none, missing or not a number: the config's
    const std::filesystem::path path = dl::menu::SettingsPath(kSave);
    std::filesystem::remove(path);
    CHECK(LoadViewDistance(path, 3.0f) == 3.0f);
    const Volumes chosen{0.5f, 0.2f, 1.0f, 0.0f};
    CHECK(SaveSettingsFile(path, chosen, 2.25f, {}));
    CHECK(LoadViewDistance(path, 3.0f) == 2.25f && dl::menu::LoadSettingsFile(path, Volumes{}).ambience == 0.2f);
    CHECK(ReadViewDistanceText("[camera]\nview_distance = far\n", 3.0f) == 3.0f);
    CHECK(ReadViewDistanceText("[sound]\nmaster = 1\n", 3.5f) == 3.5f);
    CHECK(ReadViewDistanceText("[camera]\nview_distance = 20\n", 3.0f) == 8.0f);
    CHECK(ReadViewDistanceText("[camera]\nview_distance = 0\n", 3.0f) == 1.0f);
    std::filesystem::remove(path);
}

void TestChoices()
{
    using dl::menu::Choices;
    Menu m(kSave, Volumes{}, MenuSettings{});
    m.OpenPause();
    CursorTo(m, Item::Settings);
    m.Press(Key::Confirm);
    // the speed of the mouse: the shipped one in the middle of its bar, ten steps from end to end
    CHECK(std::fabs(m.BarPart(Item::MouseSpeed) - 0.5f) < 1.0e-4f);
    CursorTo(m, Item::MouseSpeed);
    CHECK(m.Press(Key::Right) == Action::ApplyChoices && std::fabs(m.BarPart(Item::MouseSpeed) - 0.6f) < 1.0e-4f);
    CHECK(m.SetBar(1.0f) == Action::ApplyChoices && std::fabs(m.Chosen().mouseSpeed - dl::menu::kMouseFast) < 1.0e-6f);
    CHECK(m.SetBar(1.0f) == Action::None && m.Press(Key::Confirm) == Action::None);
    // a switch: left, right and confirm all change it to its other word
    for (const Item item : {Item::InvertY, Item::FullScreen, Item::LargeLines})
    {
        CursorTo(m, item);
        for (const Key key : {Key::Left, Key::Right, Key::Confirm})
        {
            Choices before = m.Chosen();
            CHECK(m.Press(key) == Action::ApplyChoices);
            Choices after = m.Chosen();
            CHECK(dl::menu::SwitchOf(after, item) != dl::menu::SwitchOf(before, item));
        }
        CHECK(m.Shown() == Screen::Settings && m.SetBar(0.5f) == Action::None);
    }
    CHECK(m.Press(Key::Back) == Action::SaveSettings);
    // the file: every choice comes back, over the config's
    const std::filesystem::path path = dl::menu::SettingsPath(kSave);
    CHECK(dl::menu::SaveSettingsFile(path, Volumes{}, 3.0f, m.Chosen()));
    const Choices read = dl::menu::LoadChoices(path, Choices{});
    CHECK(std::fabs(read.mouseSpeed - dl::menu::kMouseFast) < 1.0e-6f && read.invertY && read.fullScreen && read.largeLines);
    std::filesystem::remove(path);
    CHECK(!dl::menu::LoadChoices(path, Choices{}).invertY);
    // a config may ask for a faster mouse than the bar does; the bar is full then, and the speed kept until it is moved
    dl::Config c;
    c.ParseString("[mouse]\nsensitivity = 0.01\n");
    m.SetChoices(dl::menu::ReadChoices(c));
    CHECK(m.Chosen().mouseSpeed == 0.01f && m.BarPart(Item::MouseSpeed) == 1.0f);
}

void TestMenuSettings()
{
    using dl::menu::ReadMenuSettings;
    dl::Config c;
    c.ParseString("[menu]\nvolume_steps = 99\ntop = -1\nrow_spacing = 9\npause_dim = nan\ntitle_dim = 4\n");
    const MenuSettings s = ReadMenuSettings(c);
    CHECK(s.volumeSteps == 20 && s.top == 0.1f && s.rowSpacing == 3.0f && s.pauseDim == MenuSettings{}.pauseDim &&
          s.titleDim == 1.0f);
    c.ParseString("[menu]\nvolume_steps = 0\n");
    CHECK(ReadMenuSettings(c).volumeSteps == 2);
    // a menu holds what it is given to the ranges too
    MenuSettings wild;
    wild.volumeSteps = 1000;
    CHECK(Menu(kSave, Volumes{}, wild).Settings().volumeSteps == 20);
    // the shipped config writes the defaults
    dl::Config shipped;
    if (shipped.LoadFile("config/default.ini").errors.empty())
    {
        const MenuSettings d{};
        const MenuSettings r = ReadMenuSettings(shipped);
        CHECK(shipped.Has("menu", "volume_steps") && shipped.Has("menu", "top"));
        CHECK(shipped.Has("menu", "row_spacing") && shipped.Has("menu", "pause_dim") && shipped.Has("menu", "title_dim"));
        CHECK(r.volumeSteps == d.volumeSteps && r.top == d.top && r.rowSpacing == d.rowSpacing &&
              r.pauseDim == d.pauseDim && r.titleDim == d.titleDim);
        CHECK(shipped.Has("mouse", "sensitivity") && shipped.Has("window", "full_screen") && shipped.Has("text", "large_lines"));
        CHECK(dl::menu::ReadChoices(shipped).mouseSpeed == dl::menu::Choices{}.mouseSpeed);
        CHECK(shipped.Has("camera", "near_distance") && shipped.Has("camera", "far_distance"));
        CHECK(shipped.Has("camera", "view_distance"));
        CHECK(r.viewNear == d.viewNear && r.viewFar == d.viewFar && r.viewStart == d.viewStart);
    }
    else
    {
        CHECK(false); // config/default.ini not found from the working directory
    }
}

bool Inside(const dl::subtitle::Box& b, float width, float height)
{
    return b.x >= 0.0f && b.y >= 0.0f && b.Right() <= width && b.Bottom() <= height;
}

/// Every box of `l` inside its window, the rows one under the other, the cursor left of its row.
bool Sound(const dl::menuscreen::Layout& l, int cursor)
{
    bool ok = !l.rows.empty() && Inside(l.cursor, l.width, l.height);
    for (std::size_t i = 0; i < l.rows.size(); ++i)
    {
        const dl::menuscreen::Row& r = l.rows[i];
        ok = ok && Inside(r.text, l.width, l.height) && (r.bar.w <= 0.0f || Inside(r.bar, l.width, l.height));
        ok = ok && (r.bar.w <= 0.0f || r.bar.x > r.text.Right());
        if (i > 0)
        {
            ok = ok && r.text.y >= l.rows[i - 1].text.Bottom() && r.text.x == l.rows[i - 1].text.x;
        }
    }
    const dl::menuscreen::Row& at = l.rows[static_cast<std::size_t>(cursor)];
    return ok && l.cursorRow == cursor && l.cursor.Right() < at.text.x && l.cursor.y >= at.text.y && l.cursor.Bottom() <= at.text.Bottom();
}

/// Every row found again from a point on it and every square of a bar from a point in it, nothing beside them.
bool Picked(const dl::menuscreen::Layout& l)
{
    using dl::menuscreen::BarAt;
    using dl::menuscreen::RowAt;
    bool ok = RowAt(l, l.column.x - 1.0f, l.rows[0].text.y) == -1 && RowAt(l, l.rows[0].text.x, l.column.y - 1.0f) == -1 &&
              RowAt(l, l.rows[0].text.x, l.column.Bottom() + 1.0f) == -1;
    for (int i = 0; i < static_cast<int>(l.rows.size()); ++i)
    {
        const dl::menuscreen::Row& r = l.rows[static_cast<std::size_t>(i)];
        ok = ok && RowAt(l, r.text.x + 1.0f, r.text.y) == i && RowAt(l, r.text.x + 1.0f, r.text.y + l.rowHeight - 1.0f) == i;
        for (int step = 0; r.bar.w > 0.0f && step < l.steps; ++step)
        {
            const float x = r.bar.x + l.pitch * static_cast<float>(step) + 0.5f * l.square;
            ok = ok && std::fabs(BarAt(l, i, x) * static_cast<float>(l.steps) - static_cast<float>(step + 1)) < 1e-3f;
        }
        ok = ok && BarAt(l, i, r.text.x) < 0.0f;
        const float held = r.bar.w > 0.0f ? 1.0f : -1.0f; // a hand that holds a bar and leaves it to either side
        ok = ok && dl::menuscreen::BarHeldAt(l, i, l.width) == held && dl::menuscreen::BarHeldAt(l, i, 0.0f) == std::min(held, 0.0f);
    }
    return ok;
}

void TestLayout()
{
    using dl::menuscreen::Arrange;
    std::filesystem::remove(kSave);
    const float sizes[][2] = {{800.0f, 600.0f}, {1280.0f, 720.0f}, {1366.0f, 768.0f}, {1600.0f, 900.0f}, {1920.0f, 1080.0f}, {3840.0f, 2160.0f}};
    for (const auto& s : sizes)
    {
        const float w = s[0];
        const float h = s[1];
        Menu m = Title();
        const dl::menuscreen::Layout title = Arrange(w, h, m);
        CHECK(Sound(title, m.Cursor()) && title.rows.size() == 5 && title.behind == MenuSettings{}.titleDim);
        CHECK(title.title.w > 0.0f && Inside(title.title, w, h) && title.title.Bottom() < title.rows[0].text.y);
        CHECK(Picked(title));
        CHECK(!title.rows[1].enabled && title.rows[0].enabled && title.rows[0].bar.w == 0.0f);
        // the title at the left, its name over its rows
        CHECK(title.side && title.title.x == title.rows[0].text.x && title.rows[0].text.Right() < 0.5f * w);
        // the settings with the steps of the default, the ambience one step down: bars lit to the volumes
        CursorTo(m, Item::Settings);
        m.Press(Key::Confirm);
        m.Press(Key::Down);
        m.Press(Key::Left);
        const dl::menuscreen::Layout set = Arrange(w, h, m);
        CHECK(Sound(set, m.Cursor()) && Picked(set) && set.steps == 10 && set.title.w == 0.0f);
        CHECK(set.rows[0].lit == 8 && set.rows[1].lit == 5 && set.rows[2].lit == 8 && set.rows[3].lit == 9);
        CHECK(set.rows.size() == 10 && set.rows[4].lit == 4 && set.rows[5].lit == 5); // the camera at 3 m of 1.5 .. 5: 0.43 of the bar
        CHECK(set.rows[4].bar.x == set.rows[0].bar.x);
        for (int i = 6; i < 9; ++i) // the switches: both words right of the row's, one after the other, on the paper
        {
            const dl::menuscreen::Row& row = set.rows[static_cast<std::size_t>(i)];
            CHECK(row.bar.w == 0.0f && !row.switched && row.off.x > row.text.Right() && row.on.x > row.off.Right());
            CHECK(row.on.Right() < set.sheet.Right());
        }
        CHECK(Inside(set.sheet, w, h) && set.sheet.x < set.rows[0].text.x && set.sheet.Bottom() > set.rows.back().text.Bottom());
        CHECK(title.sheet.w == 0.0f);
        CHECK(set.rows[1].bar.x == set.rows[0].bar.x && set.rows[0].bar.w > 9.0f * set.square);
        // the pause over the game, dimmed, and its settings too
        Menu p(kSave, Volumes{}, MenuSettings{});
        p.OpenPause();
        const dl::menuscreen::Layout pause = Arrange(w, h, p);
        CHECK(Sound(pause, p.Cursor()) && pause.behind == MenuSettings{}.pauseDim && pause.rows.size() == 4);
        // the pause at the left like the title, the dark over the whole game
        CHECK(!pause.side && pause.rows[0].text.x == title.rows[0].text.x);
        // the keys beside it, clear of the rows and inside the window; those of the camera only once she has it
        const dl::menuscreen::KeyList keys = dl::menuscreen::ArrangeKeys(pause, p, true);
        CHECK(keys.count == std::size(dl::menuscreen::kKeys) && Inside(keys.all, w, h) && keys.all.x > pause.sheet.Right());
        CHECK(dl::menuscreen::ArrangeKeys(pause, p, false).count == keys.count - dl::menuscreen::kKeysOfCamera);
        CHECK(dl::menuscreen::ArrangeKeys(title, m, true).count == 0);
        CursorTo(p, Item::Settings);
        p.Press(Key::Confirm);
        CHECK(Arrange(w, h, p).behind == MenuSettings{}.pauseDim);
    }
    // a window as wide as the rows of the pause: no list
    Menu narrow(kSave, Volumes{}, MenuSettings{});
    narrow.OpenPause();
    CHECK(dl::menuscreen::ArrangeKeys(Arrange(400.0f, 720.0f, narrow), narrow, true).count == 0);
    // 20 steps fit at 800 x 600
    MenuSettings many;
    many.volumeSteps = 20;
    Menu wide(kSave, Volumes{}, many);
    wide.OpenPause();
    CursorTo(wide, Item::Settings);
    wide.Press(Key::Confirm);
    CHECK(Sound(Arrange(800.0f, 600.0f, wide), wide.Cursor()));
    // the lowest top with the widest rows: the first row held up so the quit row still ends inside the window
    MenuSettings low;
    low.top = 0.8f;
    low.rowSpacing = 3.0f;
    for (float h : {540.0f, 1080.0f, 2160.0f})
    {
        Menu tall(kSave, Volumes{}, low);
        tall.OpenTitle();
        const dl::menuscreen::Layout l = Arrange(h * 16.0f / 9.0f, h, tall);
        CHECK(Sound(l, tall.Cursor()) && l.rows.back().text.Bottom() == h);
    }
    // no menu: no rows
    CHECK(Arrange(1280.0f, 720.0f, Menu(kSave, Volumes{}, MenuSettings{})).rows.empty());
}

/// Whether a vertex of `drawn` in the height of `row` has the warm colour of the chosen row.
bool Warm(const std::vector<dl::OverlayVertex>& drawn, const dl::menuscreen::Row& row)
{
    return std::any_of(drawn.begin(), drawn.end(), [&row](const dl::OverlayVertex& v)
                       { return v.r == 1.0f && v.g == 0.82f && v.y >= row.text.y && v.y <= row.text.Bottom(); });
}

/// The vertices `m` draws in a window of 1280 x 720.
std::vector<dl::OverlayVertex> Drawn(const Menu& m)
{
    static dl::OverlayBatch batch; // static: its vertices (8.6 MB) do not fit on the stack
    batch.Clear();
    dl::menuscreen::Draw(batch, dl::menuscreen::Arrange(1280.0f, 720.0f, m));
    CHECK(!batch.Full());
    return std::vector<dl::OverlayVertex>(batch.Data(), batch.Data() + batch.Count());
}

void TestDraw()
{
    std::filesystem::remove(kSave);
    Menu m = Title();
    const std::vector<dl::OverlayVertex> title = Drawn(m);
    bool whole = title.size() > 12;
    bool faint = false;
    for (const dl::OverlayVertex& v : title)
    {
        whole = whole && (dl::OverlayBatch::Smooth() || (v.x == std::round(v.x) && v.y == std::round(v.y))); // what the dots need
        faint = faint || (v.r == 0.58f && v.a == 1.0f); // continue, with no save
    }
    CHECK(whole && faint);
    // the dark ground first: over the whole height from the left edge, full as far as kFadeFrom and fainter from strip to strip
    // after it, each beginning where the last ends
    CHECK(title[0].x == 0.0f && title[0].y == 0.0f && title[2].y == 720.0f && title[0].a == MenuSettings{}.titleDim);
    for (std::size_t i = 6; i < 6 * dl::menuscreen::kFadeStrips; i += 6)
    {
        CHECK(title[i].x == title[i - 4].x);
        const float now = static_cast<float>(i / 6) / static_cast<float>(dl::menuscreen::kFadeStrips);
        const bool full = now <= dl::menuscreen::kFadeFrom && title[i].a == title[0].a;
        const bool fainter = now > dl::menuscreen::kFadeFrom && title[i].a < title[i - 6].a;
        CHECK(full || fainter);
    }
    // under the pause it is one rectangle over the whole window
    Menu paused = m;
    paused.OpenPause();
    const std::vector<dl::OverlayVertex> pause = Drawn(paused);
    CHECK(pause[2].x == 1280.0f && pause[2].y == 720.0f && pause[0].a == MenuSettings{}.pauseDim);
    // the same menu draws the same; a move of the cursor moves its square (a rectangle of six vertices) and nothing else
    CHECK(Drawn(m).size() == title.size());
    m.Press(Key::Down);
    const std::vector<dl::OverlayVertex> moved = Drawn(m);
    std::size_t apart = 0;
    for (std::size_t i = 0; i < moved.size() && moved.size() == title.size(); ++i)
    {
        apart += moved[i].y != title[i].y ? 1u : 0u;
    }
    CHECK(moved.size() == title.size() && apart == 6);
    const dl::menuscreen::Layout after = dl::menuscreen::Arrange(1280.0f, 720.0f, m);
    CHECK(after.cursorRow == 2 && Warm(moved, after.rows[2]) && !Warm(moved, after.rows[0])); // over continue, with no save
    CHECK(Warm(title, after.rows[0]) && !Warm(title, after.rows[2]));
    // no menu: nothing
    CHECK(Drawn(Menu(kSave, Volumes{}, MenuSettings{})).empty());
}

void TestArrival()
{
    using namespace dl::menuscreen;
    std::filesystem::remove(kSave);
    Menu m = Title();
    const Layout title = Arrange(1280.0f, 720.0f, m);
    const std::size_t last = title.rows.size() - 1;
    CHECK(BlackShare(title, 0.0f) == 1.0f && NameShare(0.0f) == 0.0f && RowShare(title, 0, 0.0f) == 0.0f);
    const float name = kNameFrom + 0.5f * kNameSeconds; // the middle: half the name, no row yet
    CHECK(std::fabs(NameShare(name) - 0.5f) < 1e-3f && RowShare(title, 0, name) == 0.0f && BlackShare(title, name) > 0.0f);
    const float rows = kRowsFrom + 0.5f * kRowSeconds;
    CHECK(std::fabs(RowShare(title, 0, rows) - 0.5f) < 1e-3f && RowShare(title, 1, rows) < 0.5f && RowShare(title, 1, rows) > RowShare(title, 2, rows));
    const float end = kRowsFrom + kRowAfterRow * static_cast<float>(last) + kRowSeconds + 0.01f;
    CHECK(BlackShare(title, end) == 0.0f && NameShare(end) == 1.0f && RowShare(title, last, end) == 1.0f && end < 1.6f);
    // the drawing follows: nothing of the words at 0, at the end the picture of a menu that stands
    static dl::OverlayBatch batch;
    const auto drawn = [&title](float seconds)
    {
        batch.Clear();
        Draw(batch, title, seconds);
        return std::vector<dl::OverlayVertex>(batch.Data(), batch.Data() + batch.Count());
    };
    const std::vector<dl::OverlayVertex> first = drawn(0.0f);
    const std::size_t black = 6 * static_cast<std::size_t>(kFadeStrips);
    bool hidden = first.size() > black + 6 && first[black].a == 1.0f && first[black].r == 0.0f;
    for (std::size_t i = black + 6; i < first.size(); ++i)
    {
        hidden = hidden && first[i].a == 0.0f;
    }
    CHECK(hidden);
    const std::vector<dl::OverlayVertex> there = drawn(end);
    const std::vector<dl::OverlayVertex> stands = Drawn(m);
    CHECK(there.size() == stands.size() && std::equal(there.begin(), there.end(), stands.begin(), stands.end(),
                                                      [](const dl::OverlayVertex& a, const dl::OverlayVertex& b) { return a.x == b.x && a.y == b.y && a.a == b.a; }));
    // the pause: all of it together, no black
    m.OpenPause();
    const Layout pause = Arrange(1280.0f, 720.0f, m);
    CHECK(BlackShare(pause, 0.0f) == 0.0f && RowShare(pause, 0, 0.0f) == 0.0f && RowShare(pause, 3, kPauseSeconds) == 1.0f);
    CHECK(std::fabs(RowShare(pause, 0, 0.5f * kPauseSeconds) - 0.5f) < 1e-3f && RowShare(pause, 0, 0.05f) == RowShare(pause, 3, 0.05f));
}

void TestSounds()
{
    using dl::menu::SoundOf;
    const auto is = [](Screen before, Screen after, Action action, const char* name) { return std::string(SoundOf(before, after, action)) == name; };
    CHECK(is(Screen::Title, Screen::Title, Action::None, "") && is(Screen::Settings, Screen::Settings, Action::ApplyVolumes, ""));
    CHECK(is(Screen::Title, Screen::Chapters, Action::None, "photo_show") && is(Screen::Pause, Screen::Settings, Action::None, "photo_show"));
    CHECK(is(Screen::Title, Screen::None, Action::NewGame, "photo_show") && is(Screen::Pause, Screen::None, Action::ToTitle, "photo_show"));
    CHECK(is(Screen::Pause, Screen::None, Action::Resume, "page_turn") && is(Screen::Settings, Screen::Title, Action::SaveSettings, "page_turn"));
}

} // namespace

void TestRepeat()
{
    constexpr float kFrame = 1.0f / 60.0f;
    const auto acts = [](dl::menu::Repeat& key, bool pressed, int frames)
    {
        int n = 0;
        for (int i = 0; i < frames; ++i)
        {
            n += key.Take(pressed && i == 0, true, kFrame) ? 1 : 0;
        }
        return n;
    };
    dl::menu::Repeat key;
    CHECK(acts(key, false, 120) == 0); // held since the screen before
    CHECK(!key.Take(false, false, kFrame));
    CHECK(acts(key, true, 20) == 1); // a press meant once
    CHECK(!key.Take(false, false, kFrame));
    const int second = acts(key, true, 60);
    CHECK(second >= 6 && second <= 9);

    Menu m(kSave, Volumes{}, MenuSettings{});
    m.OpenPause();
    CHECK(!m.OnBar());
    CHECK(CursorTo(m, Item::Settings) && m.Press(Key::Confirm) == Action::None && m.OnBar());
    CHECK(CursorTo(m, Item::InvertY) && !m.OnBar()); // a held arrow would turn a switch over and over
}

int main()
{
    dl::OverlayBatch::SetFace(dl::Face::Dot12);
    std::filesystem::remove_all(kFolder); // what a stopped run may have left
    std::filesystem::create_directories(kFolder);
    TestContinue();
    TestTitle();
    TestPause();
    TestVolumes();
    TestSettingsFile();
    TestViewDistance();
    TestChoices();
    TestMenuSettings();
    InBothFaces([&] { TestLayout(); });
    InBothFaces([&] { TestDraw(); });
    InBothFaces([&] { TestArrival(); });
    TestSounds();
    TestRepeat();
    std::filesystem::remove_all(kFolder);
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
