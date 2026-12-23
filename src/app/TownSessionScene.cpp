// TownSessionScene.cpp - TownSession: the scene side of the game in the running town (docs/DESIGN.md 3.1, 4): the
// camera at the eye, the step into a photo and the way back. What is allowed and what happens is decided by
// scene/ScenePlay.h, which knows no window; here its questions are answered from the town and its answers carried out.
#include "app/TownSession.h"

#include "app/TownRules.h"
#include "core/Log.h"

#include <algorithm>
#include <cmath>

namespace dl
{

namespace
{

constexpr float kLetGoSeconds = 0.6f; // UNITS: seconds from her eye out to behind her, once the moment has opened

} // namespace

void TownSession::StartStory(const std::filesystem::path& save)
{
    m_story = true;
    std::string error;
    if (!m_scene.OpenSave(save, error))
    {
        DL_LOG_WARN("Main", "the save is not read, a new game starts and the old file is kept as .bad: %s", error.c_str());
    }
    DL_LOG_INFO("Main", "story: %s", save.empty() ? "nothing is saved" : m_scene.Teaching() == ScenePlay::Lesson::None ? "goes on from the save" : "a new game");
}

void TownSession::PlayScene(const Frame& frame)
{
    const ScenePlay::Place here{m_player.Feet(), m_camera.Yaw(), m_camera.Pitch()};
    // F8, --layer and a start of the town's own show a moment that no photo led to: play goes on in that one
    for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
    {
        if (moment != m_scene.Moment() && scene::SceneryOf(moment).state == m_gpu.models.Target().state)
        {
            m_scene.Follow(moment, here);
            break;
        }
    }

    ScenePlay::Input in;
    in.camera.dt = frame.dt;
    in.camera.raiseHeld = frame.raiseHeld;
    in.camera.shutterPressed = frame.shutterPressed;
    in.camera.allowed = frame.walking && m_player.Grounded() && m_sinking < 0.0f && !m_shove.Holding() && !m_shot.Active() &&
                        !m_gpu.models.Switching();
    in.camera.feet = here.feet;
    in.camera.yaw = here.yaw;
    in.camera.pitch = here.pitch;
    in.returnHeld = frame.returnHeld;
    in.fitsNight = [this]
    {
        const int night = scene::SceneryOf(day::Moment::Night).state;
        return FitsInTown(m_player, m_moments, m_town, night) &&
               m_moments.Supports(m_player.Feet(), m_player.GetSettings().radius, night);
    };
    const ScenePlay::Output out = m_scene.Update(in);

    const float warm = m_scene.Camera().Matched() ? 1.0f : 0.0f;
    m_finderWarm += (warm - m_finderWarm) * (1.0f - std::exp(-10.0f * frame.dt)); // about 0.3 s
    if (const photo::Spot* spot = m_scene.Camera().Shown(); spot != nullptr && m_scene.Camera().Matched())
    {
        const float eye = m_player.GetSettings().eyeHeight;
        m_finderPose = {{spot->stand.x, spot->stand.y + eye, spot->stand.z}, spot->yaw, spot->pitch};
    }
    if (m_scene.Camera().Raised() <= 0.0f || (warm == 0.0f && m_finderWarm < 0.001f))
    {
        m_finderWarm = 0.0f;
    }
    if (!out.error.empty())
    {
        DL_LOG_ERROR("Main", "%s", out.error.c_str());
    }
    if (!m_gpu.models.Switching())
    {
        m_eyeHeld = std::max(0.0f, m_eyeHeld - frame.dt / kLetGoSeconds);
    }
    if (!out.go)
    {
        return;
    }
    m_gpu.models.GoTo(scene::SceneryOf(out.to), m_gpu.models.RippleSeconds()); // no switch runs: `allowed` asks for it
    if (out.place)
    {
        PutBody(out.at);
    }
    // into a photo the view stays the photo's until the new moment fills the screen: the harbour of the night and the one of
    // noon then change place on the same pixels. The way back opens round the figure as she stands.
    m_eyeHeld = out.to != day::Moment::Night ? 1.0f : 0.0f;
    DL_LOG_INFO("Main", "to the %s, %s", day::MomentWord(out.to), out.place ? "put at a place" : "where she stands");
}

float TownSession::AtEye() const
{
    const float held = m_eyeHeld * m_eyeHeld * (3.0f - 2.0f * m_eyeHeld);
    return std::max(m_scene.Camera().Raised(), held);
}

void TownSession::PutBody(const ScenePlay::Place& at)
{
    m_player.Place({at.feet.x, at.feet.y + m_player.GetSettings().eyeHeight, at.feet.z});
    m_camera.SetPose(m_player.Eye(), at.yaw, at.pitch);
    m_eyeFollow.Reset(m_player.Eye().y);
    m_avatarYaw = at.yaw;
    m_safe = at.feet; // the old one can be across the island
    m_stood = 0.0f;
    m_wedged = 0.0f;
    m_landDip = 0.0f;
    m_boom = 0.0f; // the camera moves out behind her again from her eye
    m_finderWarm = 0.0f;
    m_pull = 0.0f;
    m_swing = 0.0f;
    m_gaitSpeed = 0.0f;
    m_skinSpeed = 0.0f;
    m_gpu.playerLean.Restart();
    m_gpu.playerSprings.Reset();
}

} // namespace dl
