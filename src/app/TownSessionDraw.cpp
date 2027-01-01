// TownSessionDraw.cpp - TownSession: the picture of a frame and the title bar: the table of the objects drawn, the
// render with its overlay (the dot, the prompt, the words, the map) and the status line in the title.
#include "app/TownSession.h"

#include "app/TownRules.h"
#include "core/Log.h"
#include "render/Breeze.h"
#include "render/GpuDebug.h"
#include "render/Hud.h"
#include "render/Image.h"
#include "render/Projection.h"
#include "scene/Lamps.h"
#include "scene/Prompts.h"
#include "scene/Swell.h"
#include "scene/TownEffects.h"

#include <DirectXMath.h>
#include <dwmapi.h>

#include <algorithm>
#include <cmath>
#include <cstdio>

namespace dl
{

// the view leaves her back once her hand has the camera, and she is still drawn then
static_assert(CameraReach::kHold <= photo::Viewfinder::kTaken && photo::Viewfinder::kTaken < CameraReach::kSeen);

namespace
{

constexpr float kBeamStart = 2.0f; // UNITS: radians: the beam of the ending starts out of the picture and comes over the sea (data/ending.tsv beam_sea)
constexpr float kBodyCome = 14.0f; // UNITS: 1 / seconds: she is there a fifth of a second after the camera has left her eye. TUNE: 8 .. 25
constexpr float kBodyGo = 45.0f;   // UNITS: 1 / seconds: and gone in 0.06 s, before the camera is in her head. TUNE: 30 .. 80
constexpr float kNearest = 0.72f;  // UNITS: metres from the camera to her head: from nearer she fills the picture, and is not drawn. TUNE: 0.65 .. 0.85
constexpr float kBackFrom = 0.90f; // UNITS: metres: and drawn again from here on. Apart, because a corner she runs past pulls the camera in for a moment: with 5 cm between them she was gone for one frame
// a wall outside brings the camera as near as this: she turns to glass on the way and is seen as long as the camera is not in her head
constexpr float kWholeFrom = 0.80f; // UNITS: metres: nearer than this she is seen through. TUNE: 0.7 .. 1.1
constexpr float kGlassAt = 0.45f;   // UNITS: metres: here one sample of a pixel's four is left (seethrough.hlsli SEE_LEFT)
constexpr float kInHead = 0.32f;    // UNITS: metres: nearer the camera is in her hair, and she is not drawn
constexpr float kGlass = 0.25f;     // the share that is left at kGlassAt
constexpr float kMapOfferSeconds =
    40.0f; // UNITS: seconds of walking before M is offered to a player who has not opened the map
constexpr float kMapOfferStays = 15.0f; // UNITS: seconds of walking it stays. TUNE: 10 .. 60: a prompt that never goes is not read any more

prompt::Kind LessonPrompt(ScenePlay::Lesson lesson)
{
    switch (lesson)
    {
    case ScenePlay::Lesson::Raise:
        return prompt::Kind::Raise;
    case ScenePlay::Lesson::Step:
        return prompt::Kind::Walk;
    case ScenePlay::Lesson::LineUp:
        return prompt::Kind::LineUp;
    case ScenePlay::Lesson::Shutter:
        return prompt::Kind::Shutter;
    case ScenePlay::Lesson::Return:
        return prompt::Kind::Return;
    case ScenePlay::Lesson::None:
        break;
    }
    return prompt::Kind::Count;
}

} // namespace

// The gait of the figure from the way the body went in this frame, and her pose (Gpu::AnimatePlayerSkin).
void TownSession::MoveFigure(const Frame& frame, const Vec3& feet)
{
    const float travel = std::hypot(feet.x - frame.feetBeforeMove.x, feet.z - frame.feetBeforeMove.z);
    const float walkSpeed = m_player.GetSettings().walkSpeed;
    // Use actual travel rather than requested velocity, so pushing into a wall does not animate a run.
    const float moved = frame.dt > 0.0f && travel <= 2.0f * walkSpeed * frame.dt ? travel : 0.0f;
    // the speed on the ground that the legs run at, smoothed
    const float speedNow = frame.dt > 0.0f && m_player.Grounded() ? moved / frame.dt : 0.0f;
    m_gaitSpeed += (speedNow - m_gaitSpeed) * (1.0f - std::exp(-14.0f * frame.dt));
    // with clips: the clips move on by the same metres on the ground (none in the air); the speed the
    // gaits are weighed at is held in the air, so a landing comes down in the stride it left with
    if (m_gpu.playerSkinIndex >= 0)
    {
        const Player::Settings& pace = m_player.GetSettings();
        m_skinSpeed = m_player.Grounded() ? m_gaitSpeed : m_skinSpeed;
        Gpu::PlayerMotion motion;
        motion.speed = m_skinSpeed;
        motion.moved = m_player.Grounded() ? moved : 0.0f;
        motion.way[0] = motion.moved > 0.0f ? feet.x - frame.feetBeforeMove.x : 0.0f;
        motion.way[1] = motion.moved > 0.0f ? feet.z - frame.feetBeforeMove.z : 0.0f;
        motion.dt = frame.dt;
        motion.turn = m_avatarLeft;
        motion.stair = m_stair.Share();
        motion.going = m_stair.Going();
        motion.paces = {pace.strollSpeed * StairShare(0), pace.walkSpeed * StairShare(1), // each shows its own gait there too
                        pace.walkSpeed * pace.sprintMultiplier * StairShare(2)};
        motion.grounded = m_player.Grounded();
        motion.landWeight = m_player.LandWeight();
        motion.bodySpeed = m_player.Grounded() ? m_player.WalkSpeedNow() : 0.0f;
        motion.wishSpeed = m_player.WishSpeed();
        motion.brakeLeft = m_player.BrakeLeft();
        motion.turningBack = m_player.TurningBack();
        motion.reach = m_scene.Camera().Reach();
        motion.feet = feet;
        motion.yaw = m_avatarYaw;
        const int state = m_gpu.models.Target().state;
        const int seen = m_things.Reachable(m_player.Feet(), state); // the thing E would use: she looks at it
        motion.lookSet = seen >= 0;
        motion.lookAt = seen >= 0 ? m_things.HandleOf(static_cast<std::size_t>(seen)) : Vec3{};
        if (m_talk.Running() && !m_talk.Alone()) // she looks at the one she talks with
        {
            motion.lookSet = true;
            motion.lookAt = {m_talk.At().x, m_talk.At().y + 1.5f, m_talk.At().z};
        }
        else if (Vec3 facing; EndingFacing(facing)) // or at the one before her in the finale
        {
            motion.lookSet = true;
            motion.lookAt = facing;
        }
        const talk::Expression expression = talk::ExpressionOf(m_herFace, false);
        m_herFace = m_endFace; // until a line of hers is drawn again
        motion.face = expression.name;
        motion.faceWeight = expression.weight;
        motion.camera = m_camera.Position();
        motion.deed = m_handsBegin != Deed::None ? m_handsBegin : m_passage.Holds() ? Deed::Climb : m_clock.Winding() ? Deed::Wind : m_playedDeed;
        motion.drive = m_passage.Holds() ? m_passage.Height() / link::kCycle : !m_ending.empty() ? m_clock.Turns() : m_playedDrive;
        m_playedDrive += m_playedLoops * frame.dt;
        if (m_playedDeed < Deed::Wind) // the others are asked for in one frame
        {
            m_playedDeed = Deed::None;
        }
        // from the moment the line is in her hand; the clip of the knot has the hands before
        const tie::Line* held = m_scene.Ties().Held();
        motion.holds = m_lanternWork.ArmCarries() ? Holds::Lamp : held == nullptr || m_knotWork.WorksOn(m_knotWork.Knot()) ? Holds::None : Holds::Rope;
        const bool passing = m_lineRight != (m_lineToRight ? 1.0f : 0.0f);
        motion.line.up[m_lineToRight ? 1 : 0] = passing || !m_lineTrails;
        motion.line.up[m_lineToRight ? 0 : 1] = passing;
        motion.line.fist[m_lineRight >= 0.5f ? 1 : 0] = true;
        motion.floor = [this, state](float x, float z, float yTop, float yBottom, float& y) {
            return m_moments.FootFloorAt(x, z, yTop, yBottom, state, y);
        };
        motion.ramp = [this, state](float x, float z, float yTop, float yBottom, float& y) {
            return m_moments.FloorAt(x, z, yTop, yBottom, state, y);
        };
        const LightingSet& light = m_gpu.models.LightingOf(m_gpu.models.Target());
        motion.wind = Breeze(light.windStrength, light.wind, m_airSeconds);
        m_gpu.AnimatePlayerSkin(motion);
    }
}

void TownSession::SoakFigures(const Vec3& feet, float dt)
{
    const scene::Scenery now = m_gpu.models.Target();
    const float rain = m_gpu.models.RainOnFigures(now);
    const bool anew = !(now == m_wetIn); // nothing is carried from one moment into another, the wet neither (render/Wet.h)
    m_wetIn = now;
    m_wetBefore = anew ? m_wet : m_wetBefore; // for the half of a ripple that is still the moment before
    const bool under = rain > 0.0f && RoofOver(feet);
    m_wet = anew ? SettledWet(rain, under) : SoakedWet(m_wet, rain, under, dt, m_gpu.models.Wetting());
    m_gpu.models.SetSkinnedWet(m_gpu.playerSkinIndex, m_wet, m_wetBefore);
    m_gpu.cast.Soak(m_gpu.models, rain, [this](const Vec3& at) { return RoofOver(at); }, anew, dt);
}

void TownSession::BuildDrawTable(const Frame& frame)
{
    // what is drawn one by one: the town is in the static batch; here the sea, the things and the
    // halos
    scene::SceneObject* table = m_drawTable.data();
    int drawn = town::AddSea(m_camera.Position(), table, 0, kDrawCapacity, m_town.sea);
    // how high the camera is over the ground below it: the rain is thinned from the air (docs/DESIGN.md 6.11)
    {
        const Vec3 at = m_camera.Position();
        float groundY = 0.0f;
        const bool found = m_moments.FloorAt(at.x, at.z, at.y + 1.0f, -40.0f, m_gpu.models.Target().state, groundY);
        m_gpu.models.SetCameraClearance(RainClearance(at.y, found, groundY, m_town.sea)); // over the floor, or the sea
    }
    const Vec3 feet = m_player.Feet();
    bool skinShown = false; // the cooked traveller is seen (third person)
    m_airSeconds += WorldDt(frame); // the wind goes on when she is not drawn: the others stand in it too
    if (frame.orbit)
    {
        if (!frame.still) // her last pose stays behind a menu
        {
            const CostScope figureTime(m_costs, CostMeter::kFigure);
            MoveFigure(frame, feet);
        }
        // the cooked traveller is drawn by the skinned pass (PlacePlayerSkin below)
        // (and on the way to her eye until the camera is at her side: the arm's part ends there, render/CameraReach.h)
        // WHY by time and not by the distance: the act is hers, and takes as long wherever the camera stood
        // under a framed shot the eye is not the one behind her: in a narrow room that one stands at her back, and she was missing
        const Vec3 eye = m_camera.Position();
        const Vec3 head = m_player.Eye();
        const float shot = std::sqrt((eye.x - head.x) * (eye.x - head.x) + (eye.y - head.y) * (eye.y - head.y) + (eye.z - head.z) * (eye.z - head.z));
        const float away = m_shot.Weight() > 0.5f || m_shot.Coming() ? shot : m_away * (1.0f - AtEye());
        m_shotHides = m_shot.HidesHer(feet) || (m_shotHides && m_shot.Coming());
        const bool follows = AtEye() <= 0.0f && !m_shot.Active();
        const bool tooNear = away < (follows ? kInHead : m_bodySeen > 0.0f || m_shot.KeepsHer() ? kNearest : kBackFrom);
        const bool seen = !tooNear && m_scene.Camera().Reach() < CameraReach::kSeen && !m_shotHides;
        const float glass = follows ? kGlass + (1.0f - kGlass) * std::clamp((away - kGlassAt) / (kWholeFrom - kGlassAt), 0.0f, 1.0f) : 1.0f;
        const float wanted = seen ? glass : 0.0f;
        m_bodySeen += (wanted - m_bodySeen) * (1.0f - std::exp(-(wanted > 0.0f ? kBodyCome : kBodyGo) * frame.dt));
        if (AtEye() <= 0.0f && (!m_shot.Active() || m_shot.KeepsHer()))
        {
            m_bodySeen = wanted; // a wall or a scene moves the camera, no act of hers: what is wanted follows the distance by itself
        }
        skinShown = m_bodySeen > 0.03f && m_gpu.playerSkinIndex >= 0; // under one pixel of 16, at one sample a pixel
        m_gpu.models.SetSkinnedSeen(m_gpu.playerSkinIndex, m_bodySeen > 0.97f ? 1.0f : m_bodySeen);
    }
    else
    {
        // first person or flying: the body is not animated, so its springs' tails would stay where they were in the
        // world and whip through the head on the way back to third person; they start again at rest then
        m_bodySeen = 0.0f;
        m_gpu.playerSprings.Reset();
        m_gpu.playerLean.Restart(); // and the lean: else the way back leans by the whole stretch's turn and speed
    }
    CarryLantern(feet, skinShown, WorldDt(frame));
    const Vec3 cameraAt = m_camera.Position();
    const unsigned shown = scene::StateBit(m_gpu.models.OnScreen().state) | scene::StateBit(m_gpu.models.Target().state); // two during a ripple
    drawn = m_things.AddDraw(table, drawn, kDrawCapacity, &cameraAt, shown); // looks near, boxes far
    std::vector<cast::Placed> people = PeopleNow();
    const LightingSet& set = m_gpu.models.LightingOf(m_gpu.models.Target());
    const Vec3 wind = OnClothes(Breeze(set.windStrength, set.wind, m_airSeconds));
    for (cast::Placed& p : people)
    {
        p.air = m_gpu.cast.Feels(p) && !RoofOver(p.feet) ? wind : Vec3{};
    }
    if (m_gpu.cast.Has("nagi") && std::any_of(people.begin(), people.end(), [](const cast::Placed& p) { return p.name == "nagi"; }))
    {
        skinShown = false; // a scene has a figure of her, and there is one Nagi
    }
    m_gpu.WearCamera(!m_boxShut || !m_ending.empty()); // the ending shuts the box as well, and she keeps the camera
    m_gpu.PlacePlayerSkin(feet, m_avatarYaw, skinShown); // the body's place and heading are the model's world matrix
    m_gpu.models.SetFocus(FocusNow(people));
    m_gpu.models.SetSeenThrough(frame.orbit && !m_shot.Active());
    // with her in the lamp room the low wall stays: cut by a plane it stood there as a stump, and the camera looks over it;
    // a centimetre over its top, for at the height of the top the rounding took half of its pixels
    const float ringFoot = m_ringNear < town::kRingAll ? town::kPaneFoot + 0.01f : town::kPaneFoot - 1.10f;
    m_gpu.models.SetRingGone({{town::kLanternAt.x, town::kLanternAt.z}, 0.5f * town::kPaneAcross, 0.32f, ringFoot, town::kPaneHead, m_ringGone * (1.0f - AtEye()), {std::sin(m_camera.Yaw()), std::cos(m_camera.Yaw())}, m_ringNear});
    if (m_traceOut != nullptr && skinShown)
    {
        m_gpu.TracePlayer(m_traceOut, m_run.Frame(), feet, m_avatarYaw, m_player.WalkSpeedNow());
    }
    const Vec3 hand = skinShown ? LineHand(feet, frame.dt) : Hand();
    drawn = AddLines(table, drawn, &hand); // after the pose: a line in her hand ends at the hand of this frame
    const Vec3 herEyes{m_player.Feet().x, m_player.Feet().y + 1.5f, m_player.Feet().z};
    for (const cast::Placed& p : people)
    {
        if (m_endFace != talk::Face::Neutral)
        {
            m_gpu.cast.Say(p.name, m_endFace);
        }
    }
    const Vec3 seenAt = m_shot.Weight() > 0.0f ? m_shot.Last().eye : cameraAt; // what is near it moves
    m_costs.Begin(CostMeter::kPeople);
    m_gpu.cast.Place(m_gpu.models, people, herEyes, seenAt, m_gpu.models.Switching() ? ~0u : 1u << m_gpu.models.Target().state, m_gpu.models.Pace() * frame.dt);
    m_gpu.animals.Place(m_gpu.models, WorldDt(frame), feet, seenAt, shown);
    const wind::Air air = AirNow();
    m_gpu.left.Place(m_gpu.models, air, seenAt, shown);
    m_gpu.shades.Place(m_gpu.models, WorldDt(frame), seenAt, m_homes, m_scene.Moment(), m_scene.Progress());
    m_gpu.smoke.Place(m_gpu.models, WorldDt(frame), air.heading, shown);
    m_gpu.washing.Place(m_gpu.models, air, seenAt, shown);
    SoakFigures(feet, WorldDt(frame));
    m_handsSeen = m_handsSeen && m_shot.Active();
    m_gpu.cast.ClearView(m_gpu.models, m_camera.Position(), m_look.Looks() ? m_look.At() : herEyes,
                          frame.orbit && !m_talk.Running() && (!m_shot.Active() || m_handsSeen), frame.dt);
    m_costs.End(CostMeter::kPeople);
    drawn = AddPlaceholders(people, table, drawn);
    std::vector<Models::Feet> feetOfAll;
    for (const cast::Placed& p : people)
    {
        const Vec3 at = m_gpu.cast.FeetOf(p);
        feetOfAll.push_back({{at.x, at.y, at.z}, p.states});
    }
    m_gpu.models.SetPeopleFeet(std::move(feetOfAll));
    drawn = AddOpening(table, drawn);
    // the light the feet stir in the glowing sea (render/SeaEnergy.h): their speed over the ground this frame (a jump back to a
    // safe place is no stride)
    const float stride = std::hypot(feet.x - frame.feetBeforeMove.x, feet.z - frame.feetBeforeMove.z);
    m_gpu.models.SetWaterStir(DirectX::XMFLOAT3(feet.x, feet.y, feet.z),
                              frame.dt > 0.0f ? std::min(stride / frame.dt, 10.0f) : 0.0f);
    // the light: the torch at the hand goes to the renderer (docs/DESIGN.md 3.7), and a soft glow is drawn round every
    // lamp near.
    town::TorchLamp(Hand(), m_movingLamps);
    const bool lantern = town::LanternBurns(m_lampLit, m_gpu.models.Target());
    // on the room and the gallery where she can come to them; from the town, behind the title and in the opening, the light itself is all
    // there is to see (town::AddLantern below)
    if (lantern && (!m_ending.empty() || !m_lampLit))
    {
        m_movingLamps.push_back(LighthouseLamp());
    }
    const Vec3 lookedFrom = m_camera.Position();
    const float eyeAt[3] = {lookedFrom.x, lookedFrom.y, lookedFrom.z};
    const bool beam = m_endPeople == "lamp" && m_clock.Wound(); // the lamp room of the ending (docs/DESIGN.md 5.4 beat 2)
    if (beam)
    {
        town::BeamLight(kBeamStart + m_clock.Beam(), eyeAt, m_movingLamps);
    }
    LightDoorLantern();
    const float* swell = m_gpu.models.LightingOf(m_gpu.models.Target()).swell;
    const town::Swell sea{swell[0], swell[1], swell[2] * 0.017453293f};
    for (int i = 0; i < 4 && m_mastLamps >= 0.0f; ++i)
    {
        if (const beats::Standing* lamp = m_endPlaces.FindStand("boat_lamp_" + std::to_string(i + 1)); lamp != nullptr)
        {
            const town::Afloat* boat = town::MooredNear(m_town.afloat, lamp->feet.x, lamp->feet.z);
            const Vec3 at = boat != nullptr ? town::OnTheSwell(lamp->feet, *boat, m_gpu.models.Time(), sea) : lamp->feet;
            town::MastLamp(at, town::MastLampShare(i, m_mastLamps), m_movingLamps);
        }
    }
    Vec3 fathersLamp;
    const bool fathers = FathersLamp(fathersLamp);
    if (fathers)
    {
        town::GroundLampLight(fathersLamp, m_movingLamps);
    }
    if (Vec3 adrift; m_opening && town::Adrift(m_surgeFor, adrift))
    {
        drawn = town::AddAdrift(adrift, m_surgeFor, ~0u, table, drawn, kDrawCapacity, m_movingLamps);
    }
    m_gpu.models.SetMovingLamps(m_movingLamps);
    const LightingSettings& light = m_gpu.models.Lighting();
    drawn = town::AddPanes(lantern, eyeAt, table, drawn, kDrawCapacity); // before the glow, which lies over it
    drawn = town::AddLantern(lantern, eyeAt, table, drawn, kDrawCapacity, beam);
    if (fathers)
    {
        drawn = town::AddGroundLamp(fathersLamp, table, drawn, kDrawCapacity);
    }
    drawn = m_doors.AddLit(m_homes, m_scene.Moment(), m_scene.Progress(), lookedFrom, table, drawn, kDrawCapacity);
    drawn = m_clockParts.AddDraw(m_clock.Crank(), m_clock.Share(), lookedFrom, table, drawn, kDrawCapacity);
    if (beam)
    {
        drawn = town::AddBeam(kBeamStart + m_clock.Beam(), eyeAt, m_gpu.models.Time(), table, drawn, kDrawCapacity);
    }
    if (m_boats != Boats::None)
    {
        drawn = town::AddBoatLights(m_boatsOut, m_gpu.models.Time(), eyeAt, table, drawn, kDrawCapacity);
    }
    if (light.halos)
    {
        drawn = town::AddHalos(m_townLamps, eyeAt, light.haloCore, m_gpu.models.Time(), table, drawn, kDrawCapacity);
        // the heart of a candle's glow is smaller: with that of a street lamp the lantern round it was lost in it
        drawn = town::AddHalos(m_movingLamps, eyeAt, 0.4f * light.haloCore, m_gpu.models.Time(), table, drawn, kDrawCapacity);
    }
    if (drawn >= kDrawCapacity && !m_tableFullTold)
    {
        // what comes last (the halos of the lamps) is left out: say so once, not silently
        DL_LOG_WARN("Main", "the draw table is full (%d objects): what is added last is not drawn", kDrawCapacity);
        m_tableFullTold = true;
    }
    m_gpu.models.SetObjects(table, drawn);
    const Vec3 eye = m_camera.Position();
    m_gpu.AnimateSkinTest(m_gpu.models.Time(),
                          &eye); // --skin-test only: the test figure's pose, its eyes on the camera
}

prompt::Shown TownSession::KeyPrompt(const Frame& frame, bool lineShown) const
{
    const bool free = frame.walking && !m_wayBack.Sinking() && !m_book.IsOpen() && !m_beat.Locked() && !m_passage.Busy();
    const bool asks = frame.walking && !m_wayBack.Sinking() && !m_book.IsOpen(); // WHY without Locked: a scene that has stopped her waits for its key all the same
    const bool active = free && m_scene.Camera().Reach() <= 0.0f; // the camera in her hands: E does nothing
    const bool offerMap = !m_opening && !m_beat.Playing() && m_ending.empty() && !m_mapOpened && m_walkSeconds >= kMapOfferSeconds &&
                          m_walkSeconds < kMapOfferSeconds + kMapOfferStays;
    const bool told = free && !m_shot.Active() && !m_gpu.models.Switching(); // what is only told waits for a shot, and for the print whose caption stands in its place
    prompt::Asked now;
    now.talking = m_talk.Running();
    now.lineRead = m_talk.LineRead();
    now.photosTold = m_photosRaised || m_fan.OnScreen() || m_boxShut || !m_ending.empty();
    now.words = lineShown;
    now.beat = !m_beat.Prompt().empty();
    now.beatKey = m_beat.Prompt() == "aim"       ? prompt::Kind::Raise
                  : m_beat.Prompt() == "shutter" ? prompt::Kind::Shutter
                  : m_beat.Prompt() == "wound"   ? prompt::Kind::Wind
                  : m_beat.Prompt() == "use" && asks ? prompt::KindOf(m_beat.PromptVerb(), prompt::Kind::Open)
                                                     : prompt::Kind::Count;
    now.studio = active && AtStudio();
    now.person = PersonInReach(free) != nullptr || FestivalPersonInReach(free) != nullptr;
    now.door = DoorInReach(free) != nullptr;
    if (active && !m_shove.Holding() && m_things.Held().empty())
    {
        const tie::Act act = m_scene.Ties().Offer(m_player.Feet(), m_scene.Moment(), m_scene.Progress());
        now.lineHasKey = act != tie::Act::None || m_scene.Ties().Held() != nullptr || AtWork();
        now.line = m_justTied || AtWork() ? prompt::Kind::Count : PromptOfLine(act);
    }
    if (const link::Way* way = WayHere(frame); way != nullptr)
    {
        now.way = prompt::KindOf(way->verb, prompt::Kind::Count);
    }
    if (m_story && !m_boxShut && told && !m_beat.HoldsCamera() && !m_gpu.models.Switching())
    {
        now.lesson = LessonPrompt(m_scene.Teaching());
    }
    now.walk = m_story && m_ending.empty() && !m_walkTold && active && told;
    now.notebook = m_offerBookLeft > 0.0f && active && told && !m_book.News(); // the slip has the same key
    const bool looks = m_shoveShown > 0.0f && !m_shove.Holding(); // at what she has just set in its place: nothing else is offered yet
    return prompt::OnScreen(ChoosePrompt(m_town, m_things, m_player, m_gpu.models.Target().state, active && !looks, offerMap, m_shove.Holding(), m_moveTold), now);
}

bool TownSession::PromptPoint(prompt::Kind kind, const Frame& frame, Vec3& at) const
{
    using prompt::Kind;
    const Vec3 feet = m_player.Feet();
    const auto over = [&at](const Vec3& ground, float high)
    {
        at = {ground.x, ground.y + high, ground.z};
        return true;
    };
    constexpr float kChest = 1.25f; // UNITS: metres over the feet of a person. TUNE
    constexpr float kKnob = 1.1f;   // UNITS: metres over a doorstep or the foot of a ladder
    switch (kind)
    {
    case Kind::Talk:
    {
        const stand::Stand* person = PersonInReach(true);
        const beats::Figure* guest = person == nullptr ? FestivalPersonInReach(true) : nullptr;
        return person != nullptr ? over(person->feet, kChest) : guest != nullptr && over(guest->feet, kChest);
    }
    case Kind::Knock:
    {
        const home::Door* door = DoorInReach(true);
        return door != nullptr && over(door->at, kKnob);
    }
    case Kind::GoUp:
    case Kind::GoDown:
    {
        const link::Way* way = WayHere(frame);
        return way != nullptr && over(way->from.feet, kKnob);
    }
    case Kind::Untie:
    case Kind::Tie:
    case Kind::Change:
    case Kind::Hang:
    {
        float post = 0.0f;
        return m_scene.Ties().KnotAt(feet, m_scene.Moment(), m_scene.Progress(), at, post);
    }
    case Kind::Take:
    case Kind::Open:
    case Kind::Push:
    case Kind::Give:
    case Kind::Read:
    {
        const int thing = m_beat.Prompt().empty() ? m_things.Reachable(feet, m_gpu.models.Target().state) : -1; // the key of a scene is not that of a thing
        if (thing < 0)
        {
            return false;
        }
        at = m_things.SeenAt(static_cast<std::size_t>(thing));
        // a wide thing half behind a pillar: the line goes to a part of it that is seen
        const std::vector<town::ThingBox>& boxes = m_town.things[static_cast<std::size_t>(thing)].boxes;
        if (!boxes.empty() && !OpenToCamera(at, frame))
        {
            const float c = std::cos(boxes.front().yaw);
            const float s = std::sin(boxes.front().yaw);
            const Vec3 middle = at;
            for (const float part : {0.2f, -0.2f, 0.35f, -0.35f, 0.5f, -0.5f, 0.8f, -0.8f}) // the nearest to its middle first
            {
                const float along = part * boxes.front().half.x;
                const Vec3 beside{middle.x + along * c, middle.y, middle.z + along * s};
                if (OpenToCamera(beside, frame))
                {
                    at = beside;
                    break;
                }
            }
        }
        return true;
    }
    default:
        return false; // a key that is for no one place
    }
}

bool TownSession::OpenToCamera(const Vec3& at, const Frame& frame) const
{
    const Vec3 eye = m_camera.Position();
    const Vec3 way{at.x - eye.x, at.y - eye.y, at.z - eye.z};
    const float length = std::sqrt(way.x * way.x + way.y * way.y + way.z * way.z);
    for (float d = 0.2f; d < length - 0.35f; d += 0.1f) // the last part is the thing itself, and the wall it is on
    {
        Vec3 ball{eye.x + way.x * d / length, eye.y + way.y * d / length, eye.z + way.z * d / length};
        if (m_moments.PushOut(ball, 0.07f, frame.solidState) > 0.0f)
        {
            return false;
        }
    }
    return true;
}

void TownSession::DrawPrompt(const Frame& frame, bool lineShown)
{
    using prompt::Kind;
    const int width = m_gpu.device->Width();
    const int height = m_gpu.device->Height();
    const prompt::Shown want = KeyPrompt(frame, lineShown);
    Vec3 at{};
    const bool point = want.kind != Kind::Count && PromptPoint(want.kind, frame, at);
    const Kind now = m_tag.Kind();
    const bool down = now == Kind::Raise     ? frame.raiseHeld
                      : now == Kind::Shutter ? frame.shutterPressed
                      : now == Kind::Return  ? frame.returnHeld
                                             : prompt::TextOf(now).key[0] == 'E' && frame.useHeld;
    m_tag.Update(frame.dt, want, point ? &at : nullptr, down);
    // a scene that waits for a key and does not say which looks as if the game hangs; an error here fails the played run
    constexpr float kUntold = 3.0f; // UNITS: seconds
    const float before = m_untold;
    m_untold = m_beat.Prompt().empty() || m_tag.Alpha() > 0.0f || m_book.IsOpen() ? 0.0f : m_untold + frame.dt;
    if (before < kUntold && m_untold >= kUntold)
    {
        DL_LOG_ERROR("Stage", "a scene waits for \"%s\" and shows no key", m_beat.Prompt().c_str());
    }
    float x = 0.0f;
    float y = 0.0f;
    const bool seen = m_tag.HasPoint() && m_picture.Project(m_tag.At(), x, y) && x > 0.0f && x < 1.0f;
    const float floor = static_cast<float>(height) * (m_wordsLeft > 0.0f ? 0.78f : 0.94f); // over the line that is read
    m_tag.Draw(*m_hud, width, height, seen, seen && m_tag.Alpha() > 0.0f && OpenToCamera(m_tag.At(), frame), x * static_cast<float>(width), y * static_cast<float>(height), floor, lineShown);
}

bool TownSession::LineShown() const
{
    return m_beat.Line() != nullptr || m_talk.Shown() != nullptr || m_watch.LineLeft() > 0.0f || (m_leadLeft > 0.0f && m_wordsLeft <= 0.0f);
}

void TownSession::Render(const Frame& frame)
{
    const Vec3 pos = m_camera.Position();
    const Vec3 body = frame.walking ? m_player.Eye() : pos;
    const Vec3 dir = m_camera.Forward();
    const DirectX::XMMATRIX view = DirectX::XMMatrixLookToLH(DirectX::XMVectorSet(pos.x, pos.y, pos.z, 1.0f),
                                                             DirectX::XMVectorSet(dir.x, dir.y, dir.z, 0.0f),
                                                             DirectX::XMVectorSet(0.0f, 1.0f, 0.0f, 0.0f));
    float clear[4] = {};
    m_gpu.models.ClearColor(clear);
    ID3D11DeviceContext* context = m_gpu.device->GetContext();
    m_gpu.timer.BeginFrame(context); // the GPU time of the parts of the frame, read some frames later (the title bar)
    {
        GpuEvent frameEvent(m_gpu.device->GetAnnotation(), L"Frame");
        DrawPhotos();
        m_gpu.device->BeginFrame(clear);
        const float aspect = static_cast<float>(m_gpu.device->Width()) / static_cast<float>(m_gpu.device->Height());
        // with SMAA the grade goes into its picture, and its passes bring that onto the screen (render/Smaa.h)
        m_gpu.smaa.Begin(context, clear);
        m_costs.Begin(CostMeter::kDraw);
        {
            GpuEvent pass(m_gpu.device->GetAnnotation(), L"Opaque.Models");
            m_gpu.models.Draw(m_gpu.device->GetContext(), view,
                              MakeProjection(aspect, m_fovDeg, m_cut),
                              DirectX::XMFLOAT3(pos.x, pos.y, pos.z));
        }
        {
            GpuEvent pass(m_gpu.device->GetAnnotation(), L"Smaa");
            m_gpu.smaa.End(context);
        }
        m_costs.End(CostMeter::kDraw);
        const CostScope hudCost(m_costs, CostMeter::kHud);
        if (!m_run.Overlay())
        {
            m_gpu.finder.Draw(context, m_gpu.device->Width(), m_gpu.device->Height(), m_scene.Camera().Raised(), m_gpu.photos.Photo(ShownPhoto()),
                              m_scene.Camera().Opacity(), m_finderWarm, m_gpu.models.Time());
        }
        else if (InMenu())
        {
            DrawMenu();
            GpuEvent pass(m_gpu.device->GetAnnotation(), L"Overlay");
            const GpuScope hudTime(&m_gpu.timer, context, GpuTimer::kHud);
            m_gpu.overlay.Draw(context, *m_hud, m_gpu.device->Width(), m_gpu.device->Height());
        }
        else if (!m_fromEye)
        {
            char status[160];
            // the names of the map's data, for whoever builds it: the story shows none (the title of the window has it)
            std::snprintf(status, sizeof(status), "%s", m_story ? "" : m_town.NearestPlace(body.x, body.z));
            const float under = m_wayBack.Sinking() ? 1.0f : 0.0f;
            const bool lineShown = LineShown();
            BuildHud(*m_hud, m_gpu.device->Width(), m_gpu.device->Height(), status, under, !frame.orbit && !m_book.IsOpen());
            DrawPrompt(frame, lineShown);
            AddHoldRing(*m_hud, m_gpu.device->Width(), m_gpu.device->Height(), m_scene.Returning());
            if (m_fan.OnScreen())
            {
                // the photos have the place of the line, which comes back as they go
                m_fan.Draw(*m_hud, m_book.Photos(m_scene.Progress()), static_cast<float>(m_gpu.device->Width()),
                           static_cast<float>(m_gpu.device->Height()));
                if (m_fan.Raised())
                {
                    const prompt::Kind use = m_where == where::Step::InHand ? prompt::Kind::PickPhoto : prompt::Kind::ShowPhoto;
                    prompttag::AddStrip(*m_hud, m_gpu.device->Width(), m_gpu.device->Height(),
                                        {{"A D", "CHOOSE"}, {"SPACE", "TURN OVER"}, {"E", prompt::TextOf(use).verb}, {"Q", "PUT AWAY"}}, "", 1.0f, true);
                }
            }
            if (m_talk.Shown() == nullptr && !m_book.IsOpen())
            {
                DrawSight();
            }
            if (m_talk.Shown() != nullptr && !m_fan.Raised() && !m_fan.Showing())
            {
                DrawTalk(frame);
            }
            else if (!m_book.IsOpen())
            {
                AddWords(*m_hud, m_gpu.device->Width(), m_gpu.device->Height(), m_things.Held().c_str(), m_words.c_str(),
                         std::min(1.0f, m_wordsLeft), m_menu.Chosen().largeLines);
            }
            m_book.Draw(*m_hud);
            if (m_book.OnMap())
            {
                const MapScene scene = MakeMapScene(frame);
                BuildMap(*m_hud, scene, ComputeMapFrame(m_gpu.device->Width(), m_gpu.device->Height(), scene), &m_mapCache);
            }
            DrawEnding();
            DrawBeats();
            if (PrintSquare print{}; m_gpu.models.PrintNow(static_cast<float>(m_gpu.device->Width()) / static_cast<float>(m_gpu.device->Height()), print))
            {
                AddPrintCaption(*m_hud, m_gpu.device->Width(), m_gpu.device->Height(), print, m_printCaption);
            }
            GpuEvent pass(m_gpu.device->GetAnnotation(), L"Overlay");
            const GpuScope hudTime(&m_gpu.timer, context, GpuTimer::kHud);
            TakeLastPhoto();
            m_gpu.finder.Draw(context, m_gpu.device->Width(), m_gpu.device->Height(), m_lastFinder ? 1.0f : m_scene.Camera().Raised(),
                              m_gpu.photos.Photo(ShownPhoto()), m_scene.Camera().Opacity(), m_finderWarm,
                              m_gpu.models.Time());
            m_gpu.overlay.Draw(m_gpu.device->GetContext(), *m_hud, m_gpu.device->Width(), m_gpu.device->Height());
        }
    }
    m_gpu.timer.EndFrame(context);
    m_costs.End(CostMeter::kFrame);
    m_costs.EndFrame();
    if (!m_shotPath.empty() && ++m_frameIndex == m_shotFrames)
    {
        WritePicture(m_shotPath, "--shot", m_frameIndex);
        ++m_frameIndex; // past the count: Run ends the session after this frame
    }
    for (const script::Step* step : m_run.Pictures())
    {
        WritePicture(step->label, "--play", m_run.Frame());
    }
    m_gpu.device->EndFrame();
    if (m_measureSeconds > 0.0)
    {
        DwmFlush(); // --perf: wait for the panel as a shown window does (SetMeasure)
    }
    m_gpu.timer.Collect(context);
}

void TownSession::WritePicture(const std::string& path, const char* option, int frame)
{
    Image picture;
    std::string error;
    if (m_gpu.device->ReadBackBuffer(picture) && WriteImage(path.c_str(), picture, error))
    {
        DL_LOG_INFO("Main", "%s: frame %d written to %s", option, frame, path.c_str());
    }
    else
    {
        DL_LOG_ERROR("Main", "%s: the frame was not written: %s", option,
                     error.empty() ? "the back buffer could not be read" : error.c_str());
    }
}

void TownSession::UpdateTitle(const Frame& frame)
{
    m_fpsTimer += frame.seconds;
    ++m_fpsFrames;
    if (m_fpsTimer < 0.5)
    {
        return;
    }
    // The title bar: adapter, size, speed, where the body is, the mode and the progress. tools/check.py reads it, so
    // the words "props", "walk", "fly", "noclip" and "quay" are part of the contract.
    // the GPU time of the frame (render/GpuTimer.h), right after the frame time: a frame time that does not move with the work is
    // a cap, and this says what the GPU spends. Its parts are in the line of --perf (CostText).
    wchar_t gpuText[32] = L" | gpu n/a";
    if (m_gpu.timer.Valid())
    {
        swprintf_s(gpuText, L" | gpu %.2f ms", static_cast<double>(m_gpu.timer.Ms(GpuTimer::kFrame)));
    }
    wchar_t speed[64];
    swprintf_s(speed, L"%.1f FPS (%.2f ms)", static_cast<double>(m_fpsFrames) / m_fpsTimer,
               1000.0 * m_fpsTimer / static_cast<double>(m_fpsFrames));
    const std::wstring title = L"DualLayer | " + StateText(frame, speed, gpuText);
    m_window.SetTitle(title.c_str());
    m_fpsTimer = 0.0;
    m_fpsFrames = 0;
}

std::string TownSession::CostText() const
{
    std::string text;
    const auto add = [&text](const char* name, float ms)
    {
        char part[48];
        std::snprintf(part, sizeof(part), "%s%s %.3f", text.empty() ? "" : " ", name, static_cast<double>(ms));
        text += part;
    };
    for (std::size_t p = 0; p < GpuTimer::kNames.size() && m_gpu.timer.Valid(); ++p)
    {
        add(GpuTimer::kNames[p], m_gpu.timer.Ms(static_cast<GpuTimer::Part>(p)));
    }
    for (std::size_t p = 0; p < CostMeter::kNames.size(); ++p)
    {
        add(CostMeter::kNames[p], m_costs.Ms(static_cast<CostMeter::Part>(p)));
    }
    return text;
}

std::wstring TownSession::StateText(const Frame& frame, const wchar_t* speed, const wchar_t* gpuText) const
{
    const Vec3 body = frame.walking ? m_player.Eye() : m_camera.Position();
    const wchar_t* mode = m_collide ? (m_walk ? L"collide | walk" : L"collide | fly") : L"noclip";
    const photo::Viewfinder& finder = m_scene.Camera();
    char scene[32] = "";
    if (m_opening)
    {
        std::snprintf(scene, sizeof(scene), " | opening %d%s", m_beat.Beat(), m_gpu.models.Target().state == scene::kStateFestival ? " festival" : "");
    }
    else if (!m_ending.empty())
    {
        std::snprintf(scene, sizeof(scene), " | %s %d", m_ending.c_str(), m_beat.Beat());
    }
    wchar_t text[768];
    swprintf_s(text,
               L"%s | %d x %d | %s%s | body %.1f %.1f %.1f | %s | %s | town: %hs | "
               L"holding %hs | knows %d | falls %d | light %hs%s%s%s%s | moment %hs%hs%hs%hs%hs",
               m_gpu.device->AdapterName().c_str(), m_gpu.device->Width(), m_gpu.device->Height(), speed, gpuText,
               static_cast<double>(body.x), static_cast<double>(body.y), static_cast<double>(body.z),
               m_gpu.models.StatusLine().c_str(), mode, m_town.NearestPlace(body.x, body.z),
               m_things.Held().empty() ? "nothing" : m_things.Held().c_str(), static_cast<int>(m_scene.Progress().Facts().size()), m_wayBack.Falls(),
               kLightViewNames[m_lightView], m_book.OnMap() ? L" | map" : L"", m_book.IsOpen() && !m_book.OnMap() ? L" | notebook" : L"",
               !InMenu() ? L"" : m_story ? L" | pause" : L" | title", m_window.MouseCaptured() ? L"" : (m_book.IsOpen() ? L"" : L" | click for mouse look"), day::MomentWord(m_scene.Moment()),
               finder.Raised() >= 1.0f ? " | camera raised " : "", finder.Shown() != nullptr ? finder.Shown()->id.c_str() : "",
               finder.Matched() ? " matched" : "", scene);
    return text;
}

} // namespace dl
