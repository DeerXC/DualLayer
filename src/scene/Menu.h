// Menu.h - the title menu and the pause menu (docs/DESIGN.md 4: one save slot and the chapter menu; 10.8: the buses).
// Screens: the title (new game, continue, the chapters, settings, quit), the chapters (the opening, the first thread,
//          the free part, the finale), the pause (resume, settings, back to the title, quit) and the settings (the
//          master volume and the three buses). A Menu takes four keys and answers with what the game must do (Action);
//          it starts nothing itself.
// Save:    the game writes the save on each return to the night (Day::SaveFile); the menu only reads it. OpenTitle
//          reads it with Day::LoadFile, and continue is offered only when it loads; the Day read then is the one the
//          game continues from (Saved), so the save checked and the save played are the same.
// Volumes: a settings row is picked with confirm; then up and down move its volume one step (volume_steps of [menu]),
//          held to 0 .. 1, and confirm or back puts it down. Each step answers ApplyVolumes, so the change is heard at
//          once; leaving the settings after a change answers SaveSettings. The volumes are kept in settings.ini beside
//          the save (SaveSettingsFile), as a [sound] section with the keys of config/default.ini, and read back at the
//          next start over the config's (LoadSettingsFile): the shipped config is never written by the game.
// Words:   each item is an English word (ItemWord), said in the screen's language by core/Text.h when drawn.
// Plain C++, no Windows: tested without a window (tests/test_menu.cpp); drawn by render/MenuScreen.h.
#pragma once

#include "core/Config.h"
#include "scene/Day.h"
#include "sound/Mix.h"

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <string>
#include <system_error>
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
    ToTitle,
    Master, ///< the volumes, in the order of sound::Volumes
    Ambience,
    Music,
    Effects,
};

enum class Key
{
    Up,
    Down,
    Confirm,
    Back,
};

/// What the game must do after a key.
enum class Action
{
    None,
    NewGame,      ///< a new Day, from the opening
    Continue,     ///< play Saved()
    Chapter,      ///< jump to ChosenChapter()
    Resume,       ///< the pause menu closed
    ToTitle,      ///< the game left; the menu shows the title again
    ApplyVolumes, ///< Volumes() changed: hand them to the mixer
    SaveSettings, ///< the settings were left after a change: write Volumes() with SaveSettingsFile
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

/// The English word of an item. The Japanese rows are not in data/text_ja.tsv yet; until then the words show in
/// English.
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
    }
    return "";
}

/// The rows of `screen`, top to bottom (none for Screen::None).
inline std::vector<Item> ItemsOf(Screen screen)
{
    switch (screen)
    {
    case Screen::Title:
        return {Item::NewGame, Item::Continue, Item::Chapters, Item::Settings, Item::Quit};
    case Screen::Chapters:
        return {Item::Opening, Item::FirstThread, Item::FreePart, Item::Finale};
    case Screen::Pause:
        return {Item::Resume, Item::Settings, Item::ToTitle, Item::Quit};
    case Screen::Settings:
        return {Item::Master, Item::Ambience, Item::Music, Item::Effects};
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
    float pauseDim = 0.6f;   ///< 0 .. 1: the alpha of the dark laid over the game behind the pause menu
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

/// The file of the settings: settings.ini in the folder of the save `save`.
inline std::filesystem::path SettingsPath(const std::filesystem::path& save)
{
    return save.parent_path() / "settings.ini";
}

/// The text of the settings file: the volumes as the [sound] section of config/default.ini writes them.
inline std::string SettingsText(const sound::Volumes& v)
{
    std::ostringstream out;
    out << "# DualLayer settings (scene/Menu.h): the volumes chosen in the menu, read over config/default.ini\n";
    out << "[sound]\n";
    out << "master = " << v.master << "\n";
    out << "ambience = " << v.ambience << "\n";
    out << "music = " << v.music << "\n";
    out << "effects = " << v.effects << "\n";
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

/// Writes the volumes to `path` as the save is written (Day::SaveFile): whole to `path` + ".tmp", then renamed over
/// the old file. False when it cannot be written; the old file is then kept and no .tmp is left.
inline bool SaveSettingsFile(const std::filesystem::path& path, const sound::Volumes& v)
{
    std::filesystem::path temp = path;
    temp += ".tmp";
    std::ofstream file(temp, std::ios::binary | std::ios::trunc);
    file << SettingsText(v);
    file.close(); // flushes the text: a write that fails may show only here
    std::error_code failed;
    if (file)
    {
        std::filesystem::rename(temp, path, failed);
    }
    if (!file || failed)
    {
        std::error_code ignored;
        std::filesystem::remove(temp, ignored);
        return false;
    }
    return true;
}

/// The volumes of the settings file at `path` over `base`; `base` itself when there is no such file (the first start).
inline sound::Volumes LoadSettingsFile(const std::filesystem::path& path, const sound::Volumes& base)
{
    std::ifstream file(path, std::ios::binary);
    if (!file)
    {
        return base;
    }
    std::ostringstream all;
    all << file.rdbuf();
    return ReadSettingsText(all.str(), base);
}

class Menu
{
  public:
    /// A menu for the save at `save` (the game's one slot), starting closed with the volumes `volumes`.
    Menu(std::filesystem::path save, const sound::Volumes& volumes, const MenuSettings& settings)
        : m_save(std::move(save)), m_volumes(volumes), m_settings(Sanitize(settings))
    {
    }

    /// The title: the save read again, continue offered when it loads, the cursor on continue then and on new game
    /// otherwise.
    void OpenTitle()
    {
        day::Day read;
        m_saveError.clear();
        m_canContinue = read.LoadFile(m_save, m_saveError);
        m_saved = m_canContinue ? read : day::Day{};
        Show(Screen::Title, m_canContinue ? Item::Continue : Item::NewGame);
    }

    /// The pause menu over the game, the cursor on resume.
    void OpenPause()
    {
        Show(Screen::Pause, Item::Resume);
    }

    /// What the game must do after `key`.
    Action Press(Key key)
    {
        if (m_screen == Screen::None)
        {
            return Action::None;
        }
        if (m_adjusting)
        {
            return Adjust(key);
        }
        switch (key)
        {
        case Key::Up:
            Move(-1);
            return Action::None;
        case Key::Down:
            Move(+1);
            return Action::None;
        case Key::Confirm:
            return Confirm();
        case Key::Back:
            return Back();
        }
        return Action::None;
    }

    Screen Shown() const
    {
        return m_screen;
    }

    /// The rows of the screen shown.
    std::vector<Item> Items() const
    {
        return ItemsOf(m_screen);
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

    /// Whether up and down move the volume under the cursor.
    bool Adjusting() const
    {
        return m_adjusting;
    }

    /// The screen the settings go back to (the title or the pause).
    Screen SettingsFrom() const
    {
        return m_settingsFrom;
    }

    /// Why the save did not load at the last OpenTitle ("" when it loaded), for the log.
    const std::string& SaveError() const
    {
        return m_saveError;
    }

    /// The Day read at the last OpenTitle, to play on Action::Continue.
    const day::Day& Saved() const
    {
        return m_saved;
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

  private:
    void Show(Screen screen, Item cursorOn)
    {
        m_screen = screen;
        m_adjusting = false;
        const std::vector<Item> items = ItemsOf(screen);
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
        const std::vector<Item> items = ItemsOf(m_screen);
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
        m_adjusting = false;
        return action;
    }

    Action Confirm()
    {
        const Item item = ItemsOf(m_screen)[static_cast<std::size_t>(m_cursor)];
        switch (item)
        {
        case Item::NewGame:
            return Close(Action::NewGame);
        case Item::Continue:
            return m_canContinue ? Close(Action::Continue) : Action::None;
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
            m_chapter = item == Item::Opening       ? Chapter::Opening
                        : item == Item::FirstThread ? Chapter::FirstThread
                        : item == Item::FreePart    ? Chapter::FreePart
                                                    : Chapter::Finale;
            return Close(Action::Chapter);
        case Item::Resume:
            return Close(Action::Resume);
        case Item::ToTitle:
            OpenTitle(); // the save as the game last wrote it
            return Action::ToTitle;
        case Item::Master:
        case Item::Ambience:
        case Item::Music:
        case Item::Effects:
            m_adjusting = true;
            return Action::None;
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

    /// A key while a volume is picked: up and down step it, confirm and back put it down.
    Action Adjust(Key key)
    {
        if (key == Key::Confirm || key == Key::Back)
        {
            m_adjusting = false;
            return Action::None;
        }
        const Item item = ItemsOf(m_screen)[static_cast<std::size_t>(m_cursor)];
        float& volume = VolumeOf(m_volumes, item);
        const float stepped = StepVolume(volume, m_settings.volumeSteps, key == Key::Up);
        if (stepped == volume)
        {
            return Action::None; // already at 0 or 1
        }
        volume = stepped;
        m_changed = true;
        return Action::ApplyVolumes;
    }

    std::filesystem::path m_save;
    sound::Volumes m_volumes;
    MenuSettings m_settings;
    Screen m_screen = Screen::None;
    Screen m_settingsFrom = Screen::Title;
    int m_cursor = 0;
    bool m_adjusting = false;
    bool m_changed = false; ///< a volume moved since the settings were opened
    bool m_canContinue = false;
    std::string m_saveError;
    day::Day m_saved;
    Chapter m_chapter = Chapter::Opening;
};

} // namespace dl::menu
