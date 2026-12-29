// Menu.h - the title menu and the pause menu (docs/DESIGN.md 4: one save slot and the chapter menu; 10.8: the buses).
// Screens: the title (new game, continue, the chapters, settings, quit), the chapters (the opening, the first thread,
//          the free part, the finale), the pause (resume, skip the opening, settings, back to the title, quit) and the
//          settings (the volumes, the camera's distance, the mouse, the window and the size of the lines). A Menu takes six keys, or the pointer
//          on a row, and answers with what the game must do (Action); it starts nothing itself.
// Save:    the game writes the save (scene/ScenePlay.h); the menu only reads it. OpenTitle reads it with Day::LoadFile,
//          and continue is offered only when it loads.
// Faint:   a row that cannot be chosen is shown faint and passed over: continue without a save. Skip is no row at
//          all unless it is offered (OpenPause).
// Volumes: left and right move the bar of the settings row under the cursor one step (volume_steps of [menu]), held to
//          0 .. 1; a click sets it to the square clicked. Each change answers ApplyVolumes, so it is heard at once;
//          leaving the settings after a change answers SaveSettings. Rejected: a bar picked with confirm and then moved
//          with up and down, because nothing on the screen says so. The volumes are kept in settings.ini beside the save
//          (SaveSettingsFile), as a [sound] section with the keys of config/default.ini, and read back at the next start
//          over the config's (LoadSettingsFile): the shipped config is never written by the game.
// Distance: the follow camera's distance (docs/DESIGN.md 3.7, scene/FollowCamera.h) is a row of the settings as well,
//          drawn as a bar like a volume: its place between [camera] near_distance and far_distance is stepped as a
//          volume is (StepVolume), so each step lights one more square. The menu starts at [camera] view_distance
//          (MenuSettings::viewStart). A step answers ApplyView, for the game to hand the distance to the follow
//          camera; it is kept in settings.ini beside the volumes, and the game tells the menu what the wheel set
//          (SetViewDistance).
// Choices: the speed of the mouse is one more bar, from kMouseSlow to kMouseFast; the view turned the other way up and down, the full
//          screen and the large lines are two words each, the one that holds marked (IsSwitch): left, right, confirm and a click all
//          change it. A change answers ApplyChoices. Read from the config (ReadChoices), kept in settings.ini beside the volumes.
// Words:   each item is an English word (ItemWord), said in the screen's language by core/Text.h when drawn.
// Plain C++, no Windows: tested without a window (tests/test_menu.cpp); drawn by render/MenuScreen.h, wired into the
// game by app/TownSessionMenu.cpp.
#pragma once

#include "core/Config.h"
#include "scene/Day.h"
#include "scene/FollowCamera.h"
#include "sound/Mix.h"

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace dl::menu
{

enum class Screen
{
    None, ///< no menu: the game is played
    Title,
    Chapters,
    Pause,
    Settings,
};

/// What a row of a menu does.
enum class Item
{
    NewGame,
    Continue,
    Chapters,
    Settings,
    Quit,
    Opening, ///< the chapters of DESIGN 4, in their order
    FirstThread,
    FreePart,
    Finale,
    Resume,
    Skip, ///< the rest of the opening
    ToTitle,
    Master, ///< the volumes, in the order of sound::Volumes
    Ambience,
    Music,
    Effects,
    ViewDistance, ///< the follow camera's distance
    MouseSpeed,
    InvertY,    ///< the mouse forward looks down
    FullScreen,
    LargeLines, ///< the lines of a talk a size larger
    Back, ///< to the screen before, for the hand on the mouse
};

enum class Key
{
    Up,
    Down,
    Left,
    Right,
    Confirm,
    Back,
};

/// What the game must do after a key.
enum class Action
{
    None,
    NewGame,      ///< a new Day, from the opening
    Continue,     ///< go on from the save
    Chapter,      ///< jump to ChosenChapter()
    Resume,       ///< the pause menu closed
    Skip,         ///< past the opening, back to the night
    ToTitle,      ///< the game left for the title
    ApplyVolumes, ///< Volumes() changed: hand them to the mixer
    ApplyView,    ///< ViewDistance() changed: hand it to the follow camera
    ApplyChoices, ///< Chosen() changed: the mouse, the window, the lines
    SaveSettings, ///< the settings were left after a change: write them with SaveSettingsFile
    Quit,
};

/// The four chapters of the chapter menu (DESIGN 4).
enum class Chapter
{
    Opening,
    FirstThread,
    FreePart,
    Finale,
};

/// The English word of an item, the key of its row in data/text_ja.tsv.
inline const char* ItemWord(Item item)
{
    switch (item)
    {
    case Item::NewGame:
        return "new game";
    case Item::Continue:
        return "continue";
    case Item::Chapters:
        return "chapters";
    case Item::Settings:
        return "settings";
    case Item::Quit:
        return "quit";
    case Item::Opening:
        return "the opening";
    case Item::FirstThread:
        return "the first thread";
    case Item::FreePart:
        return "the free part";
    case Item::Finale:
        return "the finale";
    case Item::Resume:
        return "resume";
    case Item::Skip:
        return "skip the opening";
    case Item::ToTitle:
        return "back to the title";
    case Item::Master:
        return "master";
    case Item::Ambience:
        return "ambience";
    case Item::Music:
        return "music";
    case Item::Effects:
        return "effects";
    case Item::ViewDistance:
        return "camera distance";
    case Item::MouseSpeed:
        return "mouse speed";
    case Item::InvertY:
        return "mouse up and down";
    case Item::FullScreen:
        return "screen";
    case Item::LargeLines:
        return "lines";
    case Item::Back:
        return "back";
    }
    return "";
}

/// The rows of `screen`, top to bottom (none for Screen::None); `skip`: the pause offers to skip the opening.
inline std::vector<Item> ItemsOf(Screen screen, bool skip)
{
    switch (screen)
    {
    case Screen::Title:
        return {Item::NewGame, Item::Continue, Item::Chapters, Item::Settings, Item::Quit};
    case Screen::Chapters:
        return {Item::Opening, Item::FirstThread, Item::FreePart, Item::Finale, Item::Back};
    case Screen::Pause:
        return skip ? std::vector<Item>{Item::Resume, Item::Skip, Item::Settings, Item::ToTitle, Item::Quit}
                    : std::vector<Item>{Item::Resume, Item::Settings, Item::ToTitle, Item::Quit};
    case Screen::Settings:
        return {Item::Master, Item::Ambience, Item::Music, Item::Effects, Item::ViewDistance, Item::MouseSpeed, Item::InvertY,
                Item::FullScreen, Item::LargeLines, Item::Back};
    case Screen::None:
        break;
    }
    return {};
}

/// Whether `item` is a volume of the settings.
inline bool IsVolume(Item item)
{
    return item == Item::Master || item == Item::Ambience || item == Item::Music || item == Item::Effects;
}

/// Whether `item` is drawn as a bar of squares: a volume, the camera's distance or the speed of the mouse.
inline bool IsBar(Item item)
{
    return IsVolume(item) || item == Item::ViewDistance || item == Item::MouseSpeed;
}

/// Whether `item` is one of two words.
inline bool IsSwitch(Item item)
{
    return item == Item::InvertY || item == Item::FullScreen || item == Item::LargeLines;
}

/// The two words of a switch, the first the one that is not switched: rows of data/text_ja.tsv.
inline std::pair<const char*, const char*> SwitchWords(Item item)
{
    return item == Item::InvertY      ? std::pair<const char*, const char*>{"normal", "inverted"}
           : item == Item::FullScreen ? std::pair<const char*, const char*>{"window", "full"}
                                      : std::pair<const char*, const char*>{"normal", "large"};
}

// UNITS: radians a count of the mouse: the ends of the bar of its speed. The middle is [mouse] sensitivity of the shipped config, each
// step of ten is a sixth of it: from a fifth of that speed to nearly twice. TUNE
inline constexpr float kMouseSlow = 0.0004f;
inline constexpr float kMouseFast = 0.0040f;

/// What is chosen in the settings beside the volumes and the distance.
struct Choices
{
    float mouseSpeed = 0.0022f; ///< UNITS: radians a count of the mouse
    bool invertY = false;
    bool fullScreen = false;
    bool largeLines = false;
};

/// The switch of `item` (a switch only).
inline bool& SwitchOf(Choices& c, Item item)
{
    return item == Item::InvertY ? c.invertY : item == Item::FullScreen ? c.fullScreen : c.largeLines;
}

/// The volume of `item` in `v` (a volume item only).
inline float& VolumeOf(sound::Volumes& v, Item item)
{
    return item == Item::Master ? v.master : item == Item::Ambience ? v.ambience : item == Item::Music ? v.music
                                                                                                       : v.effects;
}

inline float VolumeOf(const sound::Volumes& v, Item item)
{
    return item == Item::Master ? v.master : item == Item::Ambience ? v.ambience : item == Item::Music ? v.music
                                                                                                       : v.effects;
}

/// The numbers of [menu] in the config (first guesses, TUNE by eye and ear).
struct MenuSettings
{
    int volumeSteps = 10;    ///< 2 .. 20: the steps of a volume from 0 to 1
    float top = 0.42f;       ///< 0.1 .. 0.8: the first row's top, of the window's height
    float rowSpacing = 1.8f; ///< 1.2 .. 3: from one row's top to the next one's, over the text's height
    float pauseDim = 0.45f;  ///< 0 .. 1: the alpha of the dark laid over the game behind the pause menu
    float titleDim = 0.8f;   ///< 0 .. 1: the same at the left edge of the view behind the title
    float viewNear = 1.5f;   ///< UNITS: metres, the camera distance's bar from here ([camera] near_distance)
    float viewFar = 5.0f;    ///< UNITS: metres, to here ([camera] far_distance), as follow::FarEnd holds it
    float viewStart = 3.0f;  ///< UNITS: metres, the distance the menu starts at ([camera] view_distance)
};

inline float MenuClamp(float v, float lo, float hi, float fallback)
{
    return std::isfinite(v) ? std::clamp(v, lo, hi) : fallback;
}

inline MenuSettings Sanitize(const MenuSettings& in)
{
    const MenuSettings d{};
    MenuSettings s;
    s.volumeSteps = std::clamp(in.volumeSteps, 2, 20);
    s.top = MenuClamp(in.top, 0.1f, 0.8f, d.top);
    s.rowSpacing = MenuClamp(in.rowSpacing, 1.2f, 3.0f, d.rowSpacing);
    s.pauseDim = MenuClamp(in.pauseDim, 0.0f, 1.0f, d.pauseDim);
    s.titleDim = MenuClamp(in.titleDim, 0.0f, 1.0f, d.titleDim);
    s.viewNear = MenuClamp(in.viewNear, 1.0f, 4.0f, d.viewNear); // the ranges of app/TownRules.cpp FollowSettingsFrom
    s.viewFar = follow::FarEnd(s.viewNear, in.viewFar); // the far end the camera itself gets (app/TownRules.cpp)
    s.viewStart = MenuClamp(in.viewStart, s.viewNear, s.viewFar, std::clamp(d.viewStart, s.viewNear, s.viewFar));
    return s;
}

inline MenuSettings ReadMenuSettings(const Config& c)
{
    const MenuSettings d{};
    MenuSettings s;
    s.volumeSteps = c.GetInt("menu", "volume_steps", d.volumeSteps);
    s.top = c.GetFloat("menu", "top", d.top);
    s.rowSpacing = c.GetFloat("menu", "row_spacing", d.rowSpacing);
    s.pauseDim = c.GetFloat("menu", "pause_dim", d.pauseDim);
    s.titleDim = c.GetFloat("menu", "title_dim", d.titleDim);
    s.viewNear = c.GetFloat("camera", "near_distance", d.viewNear);
    s.viewFar = c.GetFloat("camera", "far_distance", d.viewFar);
    s.viewStart = c.GetFloat("camera", "view_distance", d.viewStart);
    return Sanitize(s);
}

/// `volume` one step of `steps` up (`up`) or down, onto the steps and held to 0 .. 1. A volume between two steps (0.75
/// of ten) goes to the next step that way (0.8 up, 0.7 down), so a step is never skipped; the 0.001 keeps a volume
/// already on a step but a float's last bit off it (0.3 * 10 = 2.9999998) where it is.
inline float StepVolume(float volume, int steps, bool up)
{
    const float n = static_cast<float>(steps);
    const float at = std::clamp(volume, 0.0f, 1.0f) * n;
    const float next = up ? std::floor(at + 0.001f) + 1.0f : std::ceil(at - 0.001f) - 1.0f;
    return std::clamp(next, 0.0f, n) / n;
}

/// The file of the settings: settings.ini in the folder of the save `save`; none without a save (a played run).
inline std::filesystem::path SettingsPath(const std::filesystem::path& save)
{
    return save.empty() ? std::filesystem::path() : save.parent_path() / "settings.ini";
}

/// The part of the way from `nearEnd` to `farEnd` that `distance` is, held to 0 .. 1 (the bar of the camera's distance).
/// WHY not near and far: windows.h defines both as empty macros, and this header is drawn by the game.
inline float ViewPart(float distance, float nearEnd, float farEnd)
{
    return farEnd > nearEnd ? std::clamp((distance - nearEnd) / (farEnd - nearEnd), 0.0f, 1.0f) : 0.0f;
}

/// The choices of `config` over `base`: a key written replaces base's value, the speed held to 0.0002 .. 0.02 (a config may ask for
/// more than the bar does; the bar is then full).
inline Choices ReadChoices(const Config& config, const Choices& base = {})
{
    Choices c;
    c.mouseSpeed = MenuClamp(config.GetFloat("mouse", "sensitivity", base.mouseSpeed), 0.0002f, 0.02f, base.mouseSpeed);
    c.invertY = config.GetBool("mouse", "invert_y", base.invertY);
    c.fullScreen = config.GetBool("window", "full_screen", base.fullScreen);
    c.largeLines = config.GetBool("text", "large_lines", base.largeLines);
    return c;
}

/// The text of the settings file: what is chosen, in the sections and keys of config/default.ini.
inline std::string SettingsText(const sound::Volumes& v, float viewDistance, const Choices& c)
{
    std::ostringstream out;
    out << "# DualLayer settings (scene/Menu.h): what is chosen in the menu, read over config/default.ini\n";
    out << "[sound]\n";
    out << "master = " << v.master << "\n";
    out << "ambience = " << v.ambience << "\n";
    out << "music = " << v.music << "\n";
    out << "effects = " << v.effects << "\n";
    out << "[camera]\n";
    out << "view_distance = " << viewDistance << "\n";
    out << "[mouse]\n";
    out << "sensitivity = " << c.mouseSpeed << "\n";
    out << "invert_y = " << (c.invertY ? "true" : "false") << "\n";
    out << "[window]\n";
    out << "full_screen = " << (c.fullScreen ? "true" : "false") << "\n";
    out << "[text]\n";
    out << "large_lines = " << (c.largeLines ? "true" : "false") << "\n";
    return out.str();
}

/// The volumes of a settings file's `text` over `base` (the config's): a key written replaces base's value, held to
/// 0 .. 1; a key missing or not a number keeps base's.
inline sound::Volumes ReadSettingsText(const std::string& text, const sound::Volumes& base)
{
    Config config;
    config.ParseString(text);
    const auto read = [&config](const char* key, float fallback)
    { return MenuClamp(config.GetFloat("sound", key, fallback), 0.0f, 1.0f, fallback); };
    return {read("master", base.master), read("ambience", base.ambience), read("music", base.music),
            read("effects", base.effects)};
}

/// The camera's distance of a settings file's `text` over `base` (the config's): written, it replaces base, held to
/// 1 .. 8 m (the game holds it to its own range again); missing or not a number, base.
inline float ReadViewDistanceText(const std::string& text, float base)
{
    Config config;
    config.ParseString(text);
    return MenuClamp(config.GetFloat("camera", "view_distance", base), 1.0f, 8.0f, base);
}

/// Writes what is chosen to `path` as the save is written (day::WriteWholeFile, as
/// Day::SaveFile): whole to `path` + ".tmp", on the disk, then renamed over the old file. False when it cannot be
/// written; the old file is then kept and no .tmp is left.
inline bool SaveSettingsFile(const std::filesystem::path& path, const sound::Volumes& v, float viewDistance, const Choices& c)
{
    return day::WriteWholeFile(path, SettingsText(v, viewDistance, c));
}

/// The whole text of the file at `path`; false when there is no such file.
inline bool ReadWholeFile(const std::filesystem::path& path, std::string& text)
{
    std::ifstream file(path, std::ios::binary);
    if (!file)
    {
        return false;
    }
    std::ostringstream all;
    all << file.rdbuf();
    text = all.str();
    return true;
}

/// The volumes of the settings file at `path` over `base`; `base` itself when there is no such file (the first start).
inline sound::Volumes LoadSettingsFile(const std::filesystem::path& path, const sound::Volumes& base)
{
    std::string text;
    return ReadWholeFile(path, text) ? ReadSettingsText(text, base) : base;
}

/// The camera's distance of the settings file at `path` over `base` (the config's view_distance); base without a file.
inline float LoadViewDistance(const std::filesystem::path& path, float base)
{
    std::string text;
    return ReadWholeFile(path, text) ? ReadViewDistanceText(text, base) : base;
}

/// The choices of the settings file at `path` over `base` (the config's); base without a file.
inline Choices LoadChoices(const std::filesystem::path& path, const Choices& base)
{
    std::string text;
    if (!ReadWholeFile(path, text))
    {
        return base;
    }
    Config config;
    config.ParseString(text);
    return ReadChoices(config, base);
}

class Menu
{
  public:
    /// A menu for the save at `save` (the game's one slot), starting closed with the volumes `volumes`.
    Menu(std::filesystem::path save, const sound::Volumes& volumes, const MenuSettings& settings)
        : m_save(std::move(save)), m_volumes(volumes), m_settings(Sanitize(settings)),
          m_viewDistance(m_settings.viewStart)
    {
    }

    /// The title: the save read again, continue offered when it loads, the cursor on continue then and on new game
    /// otherwise.
    void OpenTitle()
    {
        day::Day read;
        m_saveError.clear();
        m_canContinue = read.LoadFile(m_save, m_saveError);
        Show(Screen::Title, m_canContinue ? Item::Continue : Item::NewGame);
    }

    /// The pause menu over the game, the cursor on resume. `skip`: the evening she remembers runs (DESIGN 5.1).
    void OpenPause(bool skip = false)
    {
        m_skip = skip;
        Show(Screen::Pause, Item::Resume);
    }

    /// What the game must do after `key`.
    Action Press(Key key)
    {
        if (m_screen == Screen::None)
        {
            return Action::None;
        }
        switch (key)
        {
        case Key::Up:
            Move(-1);
            return Action::None;
        case Key::Down:
            Move(+1);
            return Action::None;
        case Key::Left:
        case Key::Right:
            return Step(key == Key::Right);
        case Key::Confirm:
            return Confirm();
        case Key::Back:
            return Back();
        }
        return Action::None;
    }

    /// The row under the cursor is a bar: the wheel and a held arrow move it.
    bool OnBar() const
    {
        return m_screen == Screen::Settings && IsBar(Items()[static_cast<std::size_t>(m_cursor)]);
    }
    int Rows() const
    {
        return static_cast<int>(Items().size());
    }

    /// The pointer moved onto row `row`: the cursor goes there, unless the row cannot be chosen.
    void Point(int row)
    {
        const std::vector<Item> items = Items();
        if (row >= 0 && row < static_cast<int>(items.size()) && Enabled(items[static_cast<std::size_t>(row)]))
        {
            m_cursor = row;
        }
    }

    /// The bar under the cursor set to `part` (0 .. 1) of its length, onto the steps: a click on one of its squares.
    Action SetBar(float part)
    {
        if (m_screen != Screen::Settings || !IsBar(Items()[static_cast<std::size_t>(m_cursor)]))
        {
            return Action::None;
        }
        const float n = static_cast<float>(m_settings.volumeSteps);
        return PutBar(std::round(std::clamp(part, 0.0f, 1.0f) * n) / n);
    }

    Screen Shown() const
    {
        return m_screen;
    }

    /// The rows of the screen shown.
    std::vector<Item> Items() const
    {
        return ItemsOf(m_screen, m_skip);
    }

    /// The row the cursor is on (an index into Items()).
    int Cursor() const
    {
        return m_cursor;
    }

    /// Whether a row can be chosen: every row but continue without a save that loads.
    bool Enabled(Item item) const
    {
        return item != Item::Continue || m_canContinue;
    }

    /// The screen the settings go back to (the title or the pause).
    Screen SettingsFrom() const
    {
        return m_settingsFrom;
    }

    /// Whether the save's file is there (the pause does not read it).
    bool HasSave() const
    {
        std::error_code failed;
        return !m_save.empty() && std::filesystem::exists(m_save, failed);
    }

    /// Why the save did not load at the last OpenTitle ("" when it loaded), for the log.
    const std::string& SaveError() const
    {
        return m_saveError;
    }

    /// The chapter of the last Action::Chapter.
    Chapter ChosenChapter() const
    {
        return m_chapter;
    }

    const sound::Volumes& Volumes() const
    {
        return m_volumes;
    }

    /// The volumes set from elsewhere. After the config is read again (F5) that is
    /// LoadSettingsFile(SettingsPath(save), ReadVolumes(config)): ReadVolumes(config) alone drops the settings file.
    void SetVolumes(const sound::Volumes& v)
    {
        m_volumes = v;
    }

    const MenuSettings& Settings() const
    {
        return m_settings;
    }

    /// UNITS: metres, the follow camera's distance the settings show.
    float ViewDistance() const
    {
        return m_viewDistance;
    }

    /// The distance set from elsewhere (LoadViewDistance at the start, the wheel in the game), held to the bar's ends.
    void SetViewDistance(float metres)
    {
        m_viewDistance = MenuClamp(metres, m_settings.viewNear, m_settings.viewFar, m_viewDistance);
    }

    /// The mouse, the window and the lines, as they are chosen.
    const Choices& Chosen() const
    {
        return m_choices;
    }

    /// The choices set from elsewhere: LoadChoices at the start and after the config is read again, the key of the full screen.
    void SetChoices(const Choices& c)
    {
        m_choices = c;
    }

    /// The part (0 .. 1) of its bar `item` stands at (a bar only).
    float BarPart(Item item) const
    {
        return IsVolume(item)             ? VolumeOf(m_volumes, item)
               : item == Item::MouseSpeed ? ViewPart(m_choices.mouseSpeed, kMouseSlow, kMouseFast)
                                          : ViewPart(m_viewDistance, m_settings.viewNear, m_settings.viewFar);
    }

  private:
    void Show(Screen screen, Item cursorOn)
    {
        m_screen = screen;
        const std::vector<Item> items = Items();
        m_cursor = 0;
        for (std::size_t i = 0; i < items.size(); ++i)
        {
            if (items[i] == cursorOn)
            {
                m_cursor = static_cast<int>(i);
            }
        }
    }

    /// The cursor `by` rows on, round past either end, over the rows that cannot be chosen.
    void Move(int by)
    {
        const std::vector<Item> items = Items();
        const int n = static_cast<int>(items.size());
        int at = m_cursor;
        for (int tried = 0; tried < n; ++tried)
        {
            at = (at + by + n) % n;
            if (Enabled(items[static_cast<std::size_t>(at)]))
            {
                m_cursor = at;
                return;
            }
        }
    }

    Action Close(Action action)
    {
        m_screen = Screen::None;
        return action;
    }

    static Chapter ChapterOf(Item item)
    {
        return item == Item::Opening       ? Chapter::Opening
               : item == Item::FirstThread ? Chapter::FirstThread
               : item == Item::FreePart    ? Chapter::FreePart
                                           : Chapter::Finale;
    }

    Action Confirm()
    {
        const Item item = Items()[static_cast<std::size_t>(m_cursor)];
        if (!Enabled(item))
        {
            return Action::None;
        }
        switch (item)
        {
        case Item::NewGame:
            return Close(Action::NewGame);
        case Item::Continue:
            return Close(Action::Continue);
        case Item::Chapters:
            Show(Screen::Chapters, Item::Opening);
            return Action::None;
        case Item::Settings:
            m_settingsFrom = m_screen;
            m_changed = false;
            Show(Screen::Settings, Item::Master);
            return Action::None;
        case Item::Quit:
            return Close(Action::Quit);
        case Item::Opening:
        case Item::FirstThread:
        case Item::FreePart:
        case Item::Finale:
            m_chapter = ChapterOf(item);
            return Close(Action::Chapter);
        case Item::Resume:
            return Close(Action::Resume);
        case Item::Skip:
            return Close(Action::Skip);
        case Item::ToTitle:
            return Close(Action::ToTitle); // the game is saved as it is left, and the title reads that save
        case Item::Back:
            return Back();
        case Item::Master:
        case Item::Ambience:
        case Item::Music:
        case Item::Effects:
        case Item::ViewDistance:
        case Item::MouseSpeed:
            return Action::None; // left and right move a bar
        case Item::InvertY:
        case Item::FullScreen:
        case Item::LargeLines:
            return Switch(item);
        }
        return Action::None;
    }

    Action Back()
    {
        switch (m_screen)
        {
        case Screen::Chapters:
            Show(Screen::Title, Item::Chapters);
            return Action::None;
        case Screen::Pause:
            return Close(Action::Resume);
        case Screen::Settings:
            Show(m_settingsFrom, Item::Settings);
            return m_changed ? Action::SaveSettings : Action::None;
        case Screen::Title: // the title has nowhere to go back to: quit is a row of its own
        case Screen::None:
            break;
        }
        return Action::None;
    }

    Action Switch(Item item)
    {
        bool& on = SwitchOf(m_choices, item);
        on = !on;
        m_changed = true;
        return Action::ApplyChoices;
    }

    /// Left or right: one step of a bar, or the other word of a switch.
    Action Step(bool up)
    {
        const Item item = Items()[static_cast<std::size_t>(m_cursor)];
        if (IsSwitch(item))
        {
            return Switch(item);
        }
        return IsBar(item) ? PutBar(StepVolume(BarPart(item), m_settings.volumeSteps, up)) : Action::None;
    }

    /// The bar under the cursor at `part`; nothing to do when it is there already.
    Action PutBar(float part)
    {
        const Item item = Items()[static_cast<std::size_t>(m_cursor)];
        if (std::fabs(BarPart(item) - part) < 1.0e-4f)
        {
            return Action::None;
        }
        m_changed = true;
        if (item == Item::MouseSpeed)
        {
            m_choices.mouseSpeed = kMouseSlow + (kMouseFast - kMouseSlow) * part;
            return Action::ApplyChoices;
        }
        if (item == Item::ViewDistance)
        {
            m_viewDistance = m_settings.viewNear + (m_settings.viewFar - m_settings.viewNear) * part;
            return Action::ApplyView;
        }
        VolumeOf(m_volumes, item) = part;
        return Action::ApplyVolumes;
    }

    std::filesystem::path m_save;
    sound::Volumes m_volumes;
    MenuSettings m_settings;
    float m_viewDistance = 3.0f; ///< UNITS: metres (MenuSettings::viewStart until SetViewDistance)
    Screen m_screen = Screen::None;
    Screen m_settingsFrom = Screen::Title;
    int m_cursor = 0;
    bool m_skip = false; ///< the pause offers to skip the opening
    bool m_changed = false; ///< something was chosen since the settings were opened
    Choices m_choices;
    bool m_canContinue = false;
    std::string m_saveError;
    Chapter m_chapter = Chapter::Opening;
};

/// A key held down does its work again and again: ten steps of a bar are one hold and not ten presses. Only what this saw go down
/// counts, so a key still held from the screen before does nothing.
class Repeat
{
  public:
    /// Once a frame. `pressed`: the key went down in this frame. True when it acts.
    bool Take(bool pressed, bool held, float seconds)
    {
        m_runs = held && (m_runs || pressed);
        if (pressed)
        {
            m_wait = kFirst;
            return true;
        }
        m_wait -= seconds;
        if (!m_runs || m_wait > 0.0f)
        {
            return false;
        }
        m_wait = kNext;
        return true;
    }

  private:
    static constexpr float kFirst = 0.4f; ///< UNITS: seconds, longer than a press meant once. TUNE: 0.3 .. 0.5
    static constexpr float kNext = 0.09f; ///< UNITS: seconds. TUNE
    bool m_runs = false;
    float m_wait = 0.0f;
};

/// The sound of what a key or a click did, "" for none: a screen or a game chosen sounds like a photo shown; back, and the pause
/// closed, like a page turned. The cursor and the bars are silent: the shortest sound of data/sounds.tsv that could stand for them
/// lasts 0.45 s, and a hand on the mouse crosses five rows in that time.
inline const char* SoundOf(Screen before, Screen after, Action action)
{
    if (before == after)
    {
        return "";
    }
    const bool chosen = after == Screen::Settings || after == Screen::Chapters || (after == Screen::None && action != Action::Resume);
    return chosen ? "photo_show" : "page_turn";
}

} // namespace dl::menu
