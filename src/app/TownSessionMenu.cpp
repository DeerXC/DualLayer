// TownSessionMenu.cpp - TownSession (app/TownSession.h): the start of a game, and the title and the pause over it
// (docs/DESIGN.md 4). What a key does is decided by scene/Menu.h and drawn by render/MenuScreen.h, which know no window;
// here the keys and the pointer are read for them and their answers carried out.
#include "app/TownSession.h"

#include "app/Input.h"
#include "core/Log.h"
#include "render/MenuScreen.h"


namespace dl
{

namespace
{

/// The keys of a menu: the arrows, those of walking, and three to confirm. Esc comes through the window.
constexpr struct
{
    int code;
    menu::Key key;
} kMenuKeys[] = {{VK_UP, menu::Key::Up},         {'W', menu::Key::Up},           {VK_DOWN, menu::Key::Down},
                 {'S', menu::Key::Down},         {VK_LEFT, menu::Key::Left},     {'A', menu::Key::Left},
                 {VK_RIGHT, menu::Key::Right},   {'D', menu::Key::Right},        {VK_RETURN, menu::Key::Confirm},
                 {VK_SPACE, menu::Key::Confirm}, {'E', menu::Key::Confirm},      {VK_BACK, menu::Key::Back},
                 {VK_TAB, menu::Key::Down}};

} // namespace

void TownSession::StartGame(GameStart start, const std::filesystem::path& save)
{
    static_assert(std::size(kMenuKeys) == std::tuple_size_v<decltype(m_menuKeyDown)>);
    m_menus = true;
    m_window.SetEscapeQuits(false);
    m_settingsFile = menu::SettingsPath(save);
    m_menu = menu::Menu(save, menu::LoadSettingsFile(m_settingsFile, sound::ReadVolumes(m_config)), menu::ReadMenuSettings(m_config));
    m_menu.SetViewDistance(menu::LoadViewDistance(m_settingsFile, m_viewDistance));
    m_menu.SetChoices(menu::LoadChoices(m_settingsFile, menu::ReadChoices(m_config)));
    m_viewDistance = m_menu.ViewDistance();
    m_viewEased = m_viewDistance;
    ShowFullScreen();
    SetSoundVolumes();
    LoadBeats();
    while (m_gpu.models.Switching())
    {
        m_gpu.models.Update(0.1f); // the session before was left in a ripple: it ends unseen
    }
    m_gpu.models.SetLightsOut(0.0f);
    m_gpu.models.SetStormNear(0.0f); // the opening left in its storm
    if (start == GameStart::Title)
    {
        ShowTitle();
        return;
    }

    m_story = true;
    m_enterSeconds = 0.0f;
    std::string error;
    if (const char* chapter = ChapterFile(start); chapter != nullptr)
    {
        if (!m_scene.OpenSave(chapter, error))
        {
            DL_LOG_ERROR("Main", "%s: %s", chapter, error.c_str());
        }
        m_scene.SaveTo({}, error); // a look at a chapter leaves the player's save alone
    }
    else if (start != GameStart::Continue)
    {
        if (!m_scene.SaveTo(save, error))
        {
            DL_LOG_WARN("Main", "the old save is not read, a new game starts: %s", error.c_str());
        }
    }
    else if (!m_scene.OpenSave(save, error))
    {
        DL_LOG_WARN("Main", "the save is not read, a new game starts: %s", error.c_str());
    }
    // what the save holds is not new, but for what was done just before the game was left: the night shows that first
    const std::set<std::string> unseen = m_scene.Progress().TakeUnseen();
    m_book.Settle(m_scene.Progress(), unseen);
    m_churchDue = false;
    m_nightFlags = m_scene.Progress().Flags();
    std::erase_if(m_nightFlags, [&unseen](const std::string& flag) { return unseen.count(flag) > 0; });
    m_passings.Restart();
    m_soraWord = SoraWord::Open;
    m_where = where::Step::Open;
    m_opening = false;
    m_links.Restart();                 // the ways of the game before
    m_lampLit = false; // the title's; the evening she remembers lights it again
    const bool saved = m_scene.Returned();
    m_gpu.models.GoTo(scene::SceneryOf(day::Moment::Night), 0.0f); // a game begins and goes on in the night
    if (saved)
    {
        GoOnFromSave();
        if (const beats::Standing* at = start == GameStart::Finale ? m_endPlaces.FindStand("chapter") : nullptr; at != nullptr)
        {
            PutBody({at->feet, at->yaw, at->pitch}); // the camera raised here meets the photo: the door is two keys away
            if (const beats::Sequence* keys = m_beats.Find("chapter_finale"); keys != nullptr)
            {
                m_beat.Start(*keys);
            }
        }
    }
    else
    {
        StartGallery();
    }
    if (m_sound.Running())
    {
        m_soundMoment = HeardMoment(); // the title showed the festival: its end is no return from a photo
        m_sound.JumpToMoment(m_soundMoment);
    }
    if (!m_run.Active() && GetForegroundWindow() == m_window.Handle())
    {
        HoldForMenu(false); // the click or the key that chose the game gives it the mouse too
    }
    DL_LOG_INFO("Main", "story: %s%s", saved ? "goes on from the save" : "a new game",
                save.empty() || ChapterFile(start) != nullptr ? ", nothing is saved" : "");
}

void TownSession::ShowTitle()
{
    m_gpu.models.GoTo(scene::kFestivalNight, 0.0f);
    m_lampLit = true;
    m_menu.OpenTitle();
    if (!m_menu.Enabled(menu::Item::Continue))
    {
        DL_LOG_INFO("Main", "title: no save to go on from (%s)", m_menu.SaveError().c_str());
    }
    HoldForMenu(true);
    if (const beats::Shot* view = m_places.FindShot("title"); view != nullptr)
    {
        const CameraPose pose = LookAt(view->eye, view->at);
        m_camera.SetPose(pose.eye, pose.yaw, pose.pitch);
    }
}

void TownSession::HoldForMenu(bool open)
{
    m_window.SetCaptureAllowed(!open);
    m_window.SetMouseCaptured(!open);
    m_window.ConsumeEscape();   // what was pressed before belongs to the one before
    m_window.ConsumeMapClick();
    m_menuKeyDown.fill(true);   // a key still held from the game, or from the menu before, must come up first
    m_menuRepeat.fill({});
    m_menuHeld = -1;
    m_menuX = -1;
    if (open)
    {
        m_menuSeconds = 0.0f;
    }
}

void TownSession::OpenPause()
{
    m_menu.SetViewDistance(m_viewDistance); // the wheel may have moved it
    m_menu.OpenPause(m_opening);
    HoldForMenu(true);
    m_sound.Play("page_turn");
    DL_LOG_INFO("Main", "pause");
}

void TownSession::MenuKeys(Frame& frame)
{
    if (!m_menus)
    {
        return;
    }
    const bool left = m_wasFocused && !frame.focused && m_story; // another window in front: the scenes and their lines wait for her
    m_wasFocused = frame.focused;
    if (!InMenu())
    {
        if (!m_book.IsOpen() && !m_fan.OnScreen() && (m_window.ConsumeEscape() || left)) // both close on Esc themselves
        {
            OpenPause();
            frame = {.focused = frame.focused, .dt = frame.dt, .seconds = frame.seconds, .walking = frame.walking, .thirdPerson = frame.thirdPerson, .orbit = frame.orbit};
        }
        return;
    }
    m_menuSeconds += frame.dt;
    frame.usePressed = false; // the menu's keys are no keys of the game
    frame.turnOverPressed = false;
    frame.shutterPressed = false;
    const bool back = frame.backPressed;
    if (back)
    {
        SpendBack(frame);
    }
    if (m_leaving != GameStart::None)
    {
        m_leaveSeconds += frame.dt;
        m_next = m_leaveSeconds >= menuscreen::kLeaveSeconds ? m_leaving : GameStart::None;
        return; // the choice is made: no key is asked any more
    }
    if (m_menu.Shown() == menu::Screen::Title && !m_run.Active() && m_menuSeconds < menuscreen::kTitleSeconds)
    {
        // WHY it takes no choice yet: a second click after "to the title" would land on a row that is still black
        bool pressed = m_window.ConsumeEscape() || back;
        pressed = m_window.ConsumeMapClick() || pressed;
        for (std::size_t i = 0; i < std::size(kMenuKeys); ++i)
        {
            pressed = input::PressedOnce(kMenuKeys[i].code, m_menuKeyDown[i], frame.focused) || pressed;
        }
        m_menuSeconds = pressed ? menuscreen::kArrived : m_menuSeconds;
        return;
    }
    menu::Menu before = m_menu;
    menu::Action action = menu::Action::None;
    for (std::size_t i = 0; i < std::size(kMenuKeys); ++i)
    {
        const menu::Key key = kMenuKeys[i].key;
        const bool pressed = input::PressedOnce(kMenuKeys[i].code, m_menuKeyDown[i], frame.focused);
        const bool again = key == menu::Key::Up || key == menu::Key::Down || ((key == menu::Key::Left || key == menu::Key::Right) && m_menu.OnBar());
        if (m_menuRepeat[i].Take(pressed, m_menuKeyDown[i] && again, frame.dt) && action == menu::Action::None)
        {
            action = m_menu.Press(key);
        }
    }
    if ((m_window.ConsumeEscape() || back) && InMenu())
    {
        action = m_menu.Press(menu::Key::Back);
    }
    if (const menu::Action pointed = MenuPointer(frame, before); pointed != menu::Action::None)
    {
        action = pointed;
    }
    if (const char* sound = menu::SoundOf(before.Shown(), m_menu.Shown(), action); sound[0] != '\0')
    {
        m_sound.Play(sound);
    }
    DoMenu(action);
    if (m_leaving != GameStart::None || m_next != GameStart::None)
    {
        m_menu = before; // a choice closes the menu: it stays on the screen, and holds the game, until the picture is black
    }
}

menu::Action TownSession::MenuPointer(const Frame& frame, menu::Menu& before)
{
    menu::Action action = menu::Action::None;
    int x = 0;
    int y = 0;
    const bool click = m_window.ConsumeMapClick();
    m_menuHeld = InMenu() && frame.focused && input::IsDown(VK_LBUTTON) && m_menuHeld < m_menu.Rows() ? m_menuHeld : -1;
    // a played run is not told where the pointer of the computer is: someone may be using it meanwhile
    if (m_run.Active() || !InMenu() || !m_window.CursorClient(x, y))
    {
        return action;
    }
    const menuscreen::Layout layout =
        menuscreen::Arrange(static_cast<float>(m_gpu.device->Width()), static_cast<float>(m_gpu.device->Height()), m_menu);
    if (m_menuHeld >= 0) // the bar goes with the hand, wherever the pointer is
    {
        m_menu.Point(m_menuHeld);
        const float part = menuscreen::BarHeldAt(layout, m_menuHeld, static_cast<float>(x));
        return part >= 0.0f ? m_menu.SetBar(part) : action;
    }
    const int row = menuscreen::RowAt(layout, static_cast<float>(x), static_cast<float>(y));
    if (click || x != m_menuX || y != m_menuY)
    {
        m_menu.Point(row);
    }
    m_menuX = x;
    m_menuY = y;
    if (click && row >= 0 && row == m_menu.Cursor()) // a faint row does not take the cursor, nor the click
    {
        before.Point(row); // the pointer may have come to it in this very frame: the row stays lit until the picture is black
        const float part = menuscreen::BarAt(layout, row, static_cast<float>(x));
        m_menuHeld = part >= 0.0f ? row : -1;
        action = part >= 0.0f ? m_menu.SetBar(part) : m_menu.Press(menu::Key::Confirm);
    }
    else if (frame.wheel != 0.0f && row == m_menu.Cursor() && m_menu.OnBar())
    {
        action = m_menu.Press(frame.wheel > 0.0f ? menu::Key::Right : menu::Key::Left);
    }
    return action;
}

void TownSession::LeaveTo(GameStart next)
{
    if (m_run.Active())
    {
        m_next = next;
        return;
    }
    m_leaving = next;
    m_leaveSeconds = 0.0f;
}

void TownSession::DoMenu(menu::Action action)
{
    using menu::Action;
    switch (action)
    {
    case Action::None:
        break;
    case Action::NewGame:
        LeaveTo(GameStart::Opening);
        break;
    case Action::Continue:
        LeaveTo(GameStart::Continue);
        break;
    case Action::Chapter:
        LeaveTo(m_menu.ChosenChapter() == menu::Chapter::Opening       ? GameStart::Opening
                : m_menu.ChosenChapter() == menu::Chapter::FirstThread ? GameStart::FirstThread
                : m_menu.ChosenChapter() == menu::Chapter::FreePart    ? GameStart::FreePart
                                                                       : GameStart::Finale);
        break;
    case Action::Resume:
        HoldForMenu(false);
        break;
    case Action::Skip:
        HoldForMenu(false);
        EndOpening();
        break;
    case Action::ToTitle:
        LeaveTo(GameStart::Title); // the end of this session writes the save, before the title reads it
        break;
    case Action::ApplyVolumes:
        SetSoundVolumes();
        break;
    case Action::ApplyView:
        m_viewDistance = m_menu.ViewDistance();
        break;
    case Action::SaveSettings:
        KeepSettings();
        break;
    case Action::ApplyChoices:
        ShowFullScreen(); // the mouse and the lines are read where they are used
        break;
    case Action::Quit:
        m_window.Close();
        break;
    }
}

void TownSession::ShowFullScreen()
{
    if (!m_run.Active()) // the window of a played run is hidden and has the size its script asks for
    {
        m_window.SetFullScreen(m_menu.Chosen().fullScreen);
    }
}

void TownSession::KeepSettings()
{
    if (m_settingsFile.empty())
    {
        return;
    }
    std::error_code failed;
    std::filesystem::create_directories(m_settingsFile.parent_path(), failed); // the save below says when it is not there
    if (!menu::SaveSettingsFile(m_settingsFile, m_menu.Volumes(), m_menu.ViewDistance(), m_menu.Chosen()))
    {
        DL_LOG_ERROR("Main", "the settings could not be written");
    }
}

void TownSession::FullScreenKey()
{
    if (!m_window.ConsumeFullScreenKey() || !m_menus)
    {
        return;
    }
    menu::Choices chosen = m_menu.Chosen();
    chosen.fullScreen = !chosen.fullScreen;
    m_menu.SetChoices(chosen);
    ShowFullScreen();
    KeepSettings();
}

void TownSession::DrawMenu()
{
    const float width = static_cast<float>(m_gpu.device->Width());
    const float height = static_cast<float>(m_gpu.device->Height());
    m_hud->Clear();
    if (m_story)
    {
        DrawBeats(); // the black and the time card of a scene stay under the pause
    }
    const menuscreen::Layout layout = menuscreen::Arrange(width, height, m_menu);
    menuscreen::Draw(*m_hud, layout, m_menuSeconds);
    menuscreen::DrawKeys(*m_hud, menuscreen::ArrangeKeys(layout, m_menu, !m_opening && !m_boxShut), m_menuSeconds);
    if (m_leaving != GameStart::None)
    {
        m_hud->AddRect(0.0f, 0.0f, width, height, {0.0f, 0.0f, 0.0f, photofan::Ease(m_leaveSeconds / menuscreen::kLeaveSeconds)});
    }
}

} // namespace dl
