// TownSessionScene.cpp - TownSession: the scene side of the game in the running town (docs/DESIGN.md 3.1, 4): the
// camera at the eye, the step into a photo and the way back. What is allowed and what happens is decided by
// scene/ScenePlay.h, which knows no window; here its questions are answered from the town and its answers carried out.
#include "app/TownSession.h"

#include "app/TownRules.h"
#include "core/Log.h"
#include "scene/TownEffects.h"

#include <algorithm>
#include <cmath>
#include <utility>

namespace dl
{

namespace
{

constexpr float kLetGoSeconds = 0.6f;  // UNITS: seconds from her eye out to behind her, once the moment has opened
constexpr float kLetGoFirst = 1.4f;    // UNITS: seconds, the same out of the first photo
constexpr char kLineBack[] = "THE LINE IS TOO SHORT: BACK TO ITS PLACE"; // a row of data/text_ja.tsv
constexpr char kLineFell[] = "THE LINE IS TOO SHORT: IT FELL"; // the same, in the evening
constexpr char kTinBox[] = "tin box"; // the thing of the map
constexpr char kNotWithout[] = "NOT WITHOUT THE BOX"; // on the lighthouse, the tin box still shut
constexpr char kPhotoFirst[] = "THE PHOTO FIRST"; // the box open, and no photo entered yet
constexpr char kDoorLantern[] = "door lantern"; // tools/map/island/parts/favours.py: its first box is on the stone, its last on the hook
constexpr char kStoneBlock[] = "lintel block"; // tools/map/island/parts/lintel.py: pushed under the lintel it holds the stair
constexpr char kAppleCrate[] = "apple crate"; // of the same place: crushed there in the night, and the stair falls
constexpr char kCrateScene[] = "apple_crate_late";
constexpr char kLee[] = "_lee"; // a rope of a favour tied on the wrong side of the wind: its name and this (data/beats.tsv)
// Flags of the Day, as the one of the evening remembered (TownSessionOpening.cpp): a game gone on with does not show the two again.
constexpr char kCrateTold[] = "crate_told"; // the crushed crate has been shown: it lies there from then on
constexpr char kLeeTold[] = "lee_told";     // the same of the rope that went slack, until it is tied elsewhere

const town::ThingDef* DoorLanternOf(const town::TownData& town)
{
    const auto thing = std::find_if(town.things.begin(), town.things.end(), [](const town::ThingDef& t) { return t.name == kDoorLantern; });
    return thing != town.things.end() && !thing->boxes.empty() ? &*thing : nullptr;
}

/// The top of the lantern's ring, by which it hangs.
Vec3 RingOf(const town::ThingBox& b)
{
    return {b.centre.x, b.centre.y + b.half.y, b.centre.z};
}

} // namespace

void TownSession::FollowStorm()
{
    // the pole of each moment, straight or bent by what hung on it before (Things::Set does nothing while it stays the same)
    for (const auto& [pole, moment] : {std::pair{"aerial evening", day::Moment::Evening}, std::pair{"aerial night", day::Moment::Night}})
    {
        m_things.Set(pole, !tie::AerialBent(m_scene.Ties(), m_scene.Progress(), moment), m_moments);
    }
    m_things.Set("aerial flags", !tie::FlagsLeft(m_scene.Ties(), m_scene.Progress()), m_moments); // open: nothing of them
    // the favours: what the storm left, and before it where a lamp was put by then
    const day::Moment moment = m_scene.Moment();
    for (const tie::Line& line : m_scene.Ties().All())
    {
        if (const tie::Kept* k = line.placed ? line.Saves() : nullptr)
        {
            const bool moved = line.Tied(m_scene.Progress(), moment).name != line.places.front().name;
            if (!line.bare && !line.InVain(m_scene.Progress()))
            {
                m_scene.Progress().Clear(kLeeTold); // tied anew, it is told anew
            }
            m_things.Set(k->shown, line.bare && moment != day::Moment::Night ? moved : line.Kept(m_scene.Progress()), m_moments);
        }
    }
    // the stair: the push itself is the act, and a save goes on with the block where she left it
    if (m_things.IsOpen(kStoneBlock))
    {
        if (!m_scene.Progress().Has("stair") && m_scene.Progress().Set("stair"))
        {
            DL_LOG_INFO("Stage", "the stair is held up by stone");
        }
    }
    if (m_scene.Progress().Has("stair"))
    {
        m_things.Set(kStoneBlock, true, m_moments);
    }
    if (m_scene.Progress().Has(kCrateTold))
    {
        m_things.Set(kAppleCrate, true, m_moments); // or a game gone on with had it whole again, and a second push would get no answer
    }
    // in the opening the boat strikes in beat 6 only: until then the storm shows the harbour without its wreck
    m_gpu.models.SetMended(m_things.Mended() || (m_opening && m_boats != Boats::Strike));
    // she sings at the church once the sea watch is written (4.6): nobody hoists the sail of the quay
    m_gpu.models.SetSail(!m_opening && m_scene.Progress().Has("sea_watch") ? scene::Sail::Down : m_sail);
}

void TownSession::PlayScene(Frame& frame)
{
    // the boats called back: their lamps are lit one by one as the night first shows them (data/beats.tsv aerial_saved), and burn from then on
    if (!m_scene.Progress().Has("aerial") || m_opening)
    {
        m_mastLamps = -1.0f;
    }
    else if (m_mastLamps >= 0.0f)
    {
        m_mastLamps += frame.dt;
    }
    else if (m_scene.Moment() == day::Moment::Night && m_nightFlags.count("aerial") > 0 && !m_beat.Playing())
    {
        m_mastLamps = 60.0f; // a game gone on with, or the scene broken off: they burn already
    }
    const ScenePlay::Place here{m_player.Feet(), m_camera.Yaw(), m_camera.Pitch()};
    // F8, --moment and a start of the town's own show a moment that no photo led to: play goes on in that one
    for (const day::Moment moment : {day::Moment::Night, day::Moment::Noon, day::Moment::Evening})
    {
        if (moment != m_scene.Moment() && scene::SceneryOf(moment).state == m_gpu.models.Target().state)
        {
            m_scene.Follow(moment, here);
            break;
        }
    }

    if (AtWork())
    {
        frame.usePressed = false; // her hands are at a knot or the lantern
    }
    m_things.Update(frame.dt);
    PlayBeats(frame);
    LearnClues(frame.dt);
    TalkToPeople(frame); // before the lines: a talk that runs has every press of E
    TieLines(frame);
    TakeLink(frame); // after those whose prompt goes before the link's

    // a short scene of the night (first_return, aerial_saved) is seen before the next photo: the shutter in its first seconds
    // left it to play on inside that photo. The opening and the ending say it by their own steps.
    const bool sceneOfNight = m_beat.HoldsCamera() && !m_opening && m_ending.empty();
    ScenePlay::Input in;
    in.camera.dt = frame.dt;
    in.camera.raiseHeld = frame.raiseHeld;
    in.camera.shutterPressed = frame.shutterPressed;
    in.camera.allowed = frame.walking && m_player.Grounded() && !m_wayBack.Sinking() && !m_shove.Holding() && !m_shot.Holds() &&
                        !m_gpu.models.Switching() && !m_talk.Running() && !m_boxShut && !sceneOfNight && !AtWork();
    in.camera.feet = here.feet;
    in.camera.yaw = here.yaw;
    in.camera.pitch = here.pitch;
    in.returnHeld = frame.returnHeld;
    in.fitsNight = [this]
    {
        FollowStorm(); // the storm was worked out just before: the place is tested against the night it left, not the one before
        const int night = scene::SceneryOf(day::Moment::Night).state;
        return FitsInTown(m_player, m_moments, m_town, night) &&
               m_moments.Supports(m_player.Feet(), m_player.GetSettings().radius, night);
    };
    const bool away = !m_scene.Returned();
    const tie::Line* held = m_scene.Ties().Held();
    const photo::Spot* seen = m_scene.Camera().Shown();
    const std::string framed = seen != nullptr ? seen->id : std::string(); // the camera is let go of in the frame of the shutter
    const day::Moment left = m_scene.Moment();
    const ScenePlay::Output out = m_scene.Update(in);
    if (out.go)
    {
        ForgetLooks(); // of the moment she leaves; what the return shows becomes due below
    }
    if (out.go && out.to == day::Moment::Night)
    {
        m_vain = VainTry(held, left);
    }
    if (held != nullptr && m_scene.Ties().Held() == nullptr && m_vain.empty()) // the way back takes it out of her hands
    {
        SayOfLine(held->Lies(m_scene.Progress(), left) ? kLineFell : kLineBack);
    }
    const bool off = in.camera.shutterPressed && !out.go && m_scene.Camera().Raised() >= 1.0f && (m_scene.Camera().Shown() != nullptr || away);
    if (off && m_story && !m_beat.Playing() && m_beats.Find("missed") != nullptr)
    {
        m_beat.Start(*m_beats.Find("missed")); // a photo that does not lie over the view yet
    }
    m_churchDue = m_churchDue || (m_story && away && m_scene.Returned() && m_beats.Find("first_return") != nullptr);
    if (m_story && m_scene.Returned() && m_scene.Moment() == day::Moment::Night && m_ending.empty())
    {
        ShowSaved(); // what she changed comes first: at the first return it shows the rule of the game
        if (!m_vain.empty() && !m_beat.Playing() && !m_shot.Active())
        {
            if (const char* told = m_vain == kCrateScene ? kCrateTold : m_vain.ends_with(kLee) ? kLeeTold : nullptr; told != nullptr)
            {
                m_scene.Progress().Set(told);
                m_nightFlags.insert(told);
            }
            ShowInNight(*m_beats.Find(m_vain));
            DL_LOG_INFO("Stage", "in vain: %s", m_vain.c_str());
            m_vain.clear();
        }
        // the memory waits for the book to be closed, and for what she can still see of her own deeds from here
        if (!out.go && m_openingDue && !m_book.IsOpen() && DueHere() == m_due.end() && !m_beat.Playing() && m_beat.Line() == nullptr && !m_shot.Active() && !m_passage.Busy() && m_player.Grounded())
        {
            if (!SayHere()) // her word over the names comes before it, not after the evening that answers it
            {
                m_openingDue = false;
                StartOpening();
                return;
            }
        }
        if (m_churchDue && !m_openingDue && !m_beat.Playing() && m_beat.Line() == nullptr && !m_shot.Active())
        {
            m_churchDue = false;
            ShowInNight(*m_beats.Find("first_return"));
        }
    }
    FollowStorm(); // the evening's pole follows the line as it is tied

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
        // as the view leaves her eye it turns this much, so that her head is not before what the photo shows; the first time round to her
        // side and level, for what she makes of it to be seen. UNITS: radians. TUNE: 0.15 .. 0.3; 0.7 .. 1.2
        const float past = m_firstStep ? 1.0f : 0.20f;
        constexpr float kLevel = -0.16f; // UNITS: radians
        const float before = m_eyeHeld;
        m_eyeHeld = std::max(0.0f, m_eyeHeld - frame.dt / (m_firstStep ? kLetGoFirst : kLetGoSeconds));
        const float level = m_firstStep && before > 0.0f ? (kLevel - m_camera.Pitch()) * (1.0f - std::exp(-3.0f * frame.dt)) : 0.0f;
        m_camera.SetPose(m_camera.Position(), m_camera.Yaw() + past * (before - m_eyeHeld), m_camera.Pitch() + level);
    }
    if (!out.go)
    {
        return;
    }
    if (!m_beat.Playing())
    {
        m_beat = {}; // the last words were about the moment she leaves
    }
    m_leadLeft = out.to != day::Moment::Night ? 0.0f : m_leadLeft; // what the way back took from her hands is said there
    // no switch runs: `allowed` asks for it. In through the print in the viewfinder, back out by the circle round her
    const bool entersPhoto = out.to != day::Moment::Night;
    m_firstStep = entersPhoto && m_story && !m_scene.Returned();
    m_printCaption = entersPhoto ? m_book.PhotoCaption(framed) : std::string();
    m_gpu.models.GoTo(scene::SceneryOf(out.to), m_gpu.models.RippleSeconds() * (!entersPhoto ? LayerRipple::kBackLonger : m_firstStep ? LayerRipple::kPrintFirst : LayerRipple::kPrintLonger),
                      entersPhoto ? LayerRipple::Shape::Print : LayerRipple::Shape::Round);
    if (out.place)
    {
        PutBody(out.at);
    }
    // into a photo the view stays the photo's until the new moment fills the screen: the harbour of the night and the one of
    // noon then change place on the same pixels. The way back opens round the figure as she stands.
    m_eyeHeld = out.to != day::Moment::Night ? 1.0f : 0.0f;
    DL_LOG_INFO("Main", "to the %s, %s", day::MomentWord(out.to), out.place ? "put at a place" : "where she stands");
}

const link::Way* TownSession::WayHere(const Frame& frame) const
{
    // the opening's own steps bring her up: E at the door before would take her past the tin box
    const bool free = !m_opening && frame.walking && m_player.Grounded() && !m_wayBack.Sinking() && !m_book.IsOpen() && !m_beat.Locked() &&
                      !m_talk.Running() && !m_shot.Holds() && !m_shove.Holding() && !m_knotWork.Busy() && !m_passage.Busy() &&
                      m_scene.Ties().Held() == nullptr && m_scene.Camera().Reach() <= 0.0f && !m_gpu.models.Switching();
    return free ? m_links.Offer(m_player.Feet(), m_camera.Yaw()) : nullptr;
}

/// Before the first photo she does not leave the lighthouse (docs/DESIGN.md 5.1): she says why, and looks back at the box.
bool TownSession::StaysUp()
{
    if (!m_story || m_opening || !m_ending.empty() || m_scene.Returned() || m_scene.Moment() != day::Moment::Night)
    {
        return false;
    }
    if (m_beat.Line() != nullptr)
    {
        return true; // her line of now first: two would lie on each other
    }
    SayOfLine(m_boxShut ? kNotWithout : kPhotoFirst);
    if (Vec3 box{}; m_boxShut && ThingAt(kTinBox, box))
    {
        m_look.Start(box, m_leadLeft);
    }
    DL_LOG_INFO("Stage", "she stays on the lighthouse: %s", m_boxShut ? "the box is shut" : "no photo is entered yet");
    return true;
}

void TownSession::TakeLink(Frame& frame)
{
    if (const link::Way* way = frame.usePressed ? WayHere(frame) : nullptr; way != nullptr && !StaysUp())
    {
        m_passage.Begin(*way, m_player.Feet());
        m_links.Take(*way);
        DL_LOG_INFO("Stage", "link %s: %s", way->name.c_str(), way->verb.c_str());
    }
    if (!m_passage.Busy())
    {
        return;
    }
    const link::End& to = m_passage.Taken().to;
    if (m_passage.Climbs())
    {
        ClimbOn(m_passage.Update(frame.dt), frame.usePressed);
    }
    else if (m_passage.Update(frame.dt))
    {
        PutBody({to.feet, to.yaw, 0.0f});
    }
    frame.keys = CameraInput{};
    frame.usePressed = false;
    frame.raiseHeld = false;
    frame.shutterPressed = false;
    frame.returnHeld = false;
    frame.resetPressed = false;
}

/// The view of a ladder (data/links.tsv), and its end; her body goes with it in WalkAndUse.
void TownSession::ClimbOn(bool up, bool skip)
{
    const link::Way& way = m_passage.Taken();
    if (up)
    {
        PutBody({way.to.feet, way.to.yaw, 0.0f}); // the picture is black now
        m_shot.HandBack();
        return;
    }
    if (skip && m_shot.Weight() >= 1.0f)
    {
        m_passage.Leave();
        return;
    }
    if (const link::View* seen = m_links.ViewOf(way.name); seen != nullptr && !m_shot.Holds() && m_passage.Climbs())
    {
        constexpr float kLong = 60.0f; // UNITS: seconds: until she is up
        m_shot.Start(LookAt(seen->eye, seen->at), 0.8f, kLong, 0.0f);
        m_shot.KeepHer();
    }
}

void TownSession::SayOfLine(const char* what)
{
    // as a line of hers, not as what she reads: she is running, and words over a place go as she leaves it
    m_leadLine = text::Say(what);
    m_leadLeft = 4.0f; // UNITS: seconds
}

void TownSession::TieLines(Frame& frame)
{
    tie::Ties& ties = m_scene.Ties();
    const Vec3 feet = m_player.Feet();
    m_handsBegin = Deed::None;
    if (ties.Update(feet, m_scene.Moment(), m_scene.Progress()))
    {
        const std::vector<tie::Line>& all = ties.All();
        const bool lies = std::any_of(all.begin(), all.end(), [&](const tie::Line& l) { return l.Lies(m_scene.Progress(), m_scene.Moment()); });
        DL_LOG_INFO("Stage", "walked off with the line: %s", lies ? "it lies on the ground" : "it is tied to the first place again");
        SayOfLine(lies ? kLineFell : kLineBack);
    }
    m_justTied = m_justTied && ties.Offer(feet, m_scene.Moment(), m_scene.Progress()) != tie::Act::None;
    if (m_wayBack.Sinking() || m_gpu.models.Switching())
    {
        if (m_knotShot)
        {
            m_shot.Release(m_followPose);
            m_knotShot = false;
        }
        m_knotWork.Stop(); // fallen, or gone from the moment: the line stays as it is, the lantern on its stone
        m_lanternWork.Stop();
    }
    if (m_knotWork.Busy())
    {
        const tie::KnotWork::Now now = frame.walking ? m_knotWork.Update(frame.dt, feet, m_avatarYaw) : tie::KnotWork::Now{};
        m_handsBegin = now.starts ? Deed::Tie : Deed::None;
        if (now.changes)
        {
            ChangeLine(feet);
        }
        if (!m_knotWork.Busy() && m_knotShot) // WHY not to its own end: until the shot goes back she can neither return nor raise the camera
        {
            m_knotShot = false;
            float yaw = m_knotYaw; // tied, the view from before looks at her through the post, with the knot over her face
            if (const Vec3* next = m_scene.Ties().NextKnot(feet, m_scene.Moment(), m_scene.Progress()); m_scene.Ties().Held() != nullptr && next != nullptr)
            {
                // WHY: the lamp post stood just outside the picture, and where the rope could go was a guess. The view turns no farther than to have it in.
                constexpr float kInView = 0.6f; // UNITS: radians from the middle of the picture, as seen from her. TUNE: 0.4 .. 0.7
                const float off = std::remainder(std::atan2(next->x - feet.x, next->z - feet.z) - yaw, 6.2831853f);
                yaw += off - std::clamp(off, -kInView, kInView);
            }
            m_followPose.yaw = yaw;
            m_shot.Release(m_followPose);
            m_camera.SetPose(m_camera.Position(), yaw, m_camera.Pitch());
        }
        return;
    }
    if (m_lanternWork.Busy())
    {
        const tie::LanternWork::Now now = frame.walking ? m_lanternWork.Update(frame.dt, feet, m_avatarYaw) : tie::LanternWork::Now{};
        m_handsBegin = now.takes ? Deed::TakeLamp : now.hangs ? Deed::Hang : Deed::None;
        if (now.changes)
        {
            ChangeLine(m_lanternWork.From());
        }
        return;
    }
    if (!frame.usePressed || !frame.walking || m_wayBack.Sinking() || m_shove.Holding() || !m_things.Held().empty() ||
        m_scene.Camera().Reach() > 0.0f)
    {
        return;
    }
    Vec3 knot{};
    float post = 0.0f;
    const bool begins = ties.KnotAt(feet, m_scene.Moment(), m_scene.Progress(), knot, post);
    const tie::Act act = ties.Offer(feet, m_scene.Moment(), m_scene.Progress());
    if (begins && act == tie::Act::Hang)
    {
        BeginLantern(feet);
    }
    else if (begins && act != tie::Act::Untie && act != tie::Act::Tie)
    {
        ChangeLine(feet); // a thing without a rope has no knot to work at
    }
    else if (begins)
    {
        m_knotWork.Begin(knot, post, feet, m_player.GetSettings().strollSpeed);
        ShowKnot(knot, feet);
    }
    if (begins || ties.Held() != nullptr)
    {
        frame.usePressed = false; // spent, or the hands are full: no other use of it this frame
    }
}

/// The work at a knot from the side: from behind her the post stands between the eye and what her hands do.
void TownSession::ShowKnot(const Vec3& knot, const Vec3& feet)
{
    // to untie: from the side that looks on to the next post, so that the view afterwards only draws back and does not turn once more
    const tie::Ties& ties = m_scene.Ties();
    const Vec3* next = ties.Held() == nullptr ? ties.NextKnot(feet, m_scene.Moment(), m_scene.Progress()) : nullptr;
    m_knotShot = ShowHands(knot, feet, 2.3f, 0.35f, 6.0f, next);
}

bool TownSession::ShowHands(const Vec3& knot, const Vec3& feet, float out, float up, float hold, const Vec3* toward)
{
    constexpr float kWide = 0.8f; // UNITS: metres to the side for each metre ahead: the half width of the picture
    constexpr float kBody = 0.35f; // UNITS: metres: half a body
    const float back = std::atan2(feet.x - knot.x, feet.z - knot.z);
    const Vec3 from = m_camera.Position();
    const float eyeAt = toward != nullptr ? std::atan2(knot.x - toward->x, knot.z - toward->z) : std::atan2(from.x - knot.x, from.z - knot.z);
    const float now = std::remainder(eyeAt - back, 6.2831853f); // where the eye is already, or is wanted: 0 behind her, half a turn before her
    const float side = now < 0.0f ? -1.0f : 1.0f;
    const float nearest = toward != nullptr ? 0.95f : std::clamp(std::abs(now), 0.95f, 1.9f); // UNITS: radians. Farther round, the flags of the line hang before the knot. WHY nearest: the eye swept half round her in 0.6 s, from the houses to the sea
    const std::vector<cast::Placed> people = PeopleNow();
    const auto cutsIn = [&](const Vec3& eye) // somebody between the eye and the knot: half a head at the edge of the picture
    {
        const float x = (knot.x - eye.x) / out;
        const float z = (knot.z - eye.z) / out;
        return std::any_of(people.begin(), people.end(), [&](const cast::Placed& p)
        {
            const float ahead = (p.feet.x - eye.x) * x + (p.feet.z - eye.z) * z;
            const float aside = std::abs((p.feet.x - eye.x) * z - (p.feet.z - eye.z) * x);
            return p.name != "nagi" && ahead > 0.0f && ahead < out - 0.3f && aside < kWide * ahead + kBody && std::abs(p.feet.y - feet.y) < 2.0f;
        });
    };
    struct Try
    {
        float turn;   ///< UNITS: radians round the knot
        bool anybody; ///< whoever cuts in
    };
    std::vector<Try> tries = {{side * nearest, toward != nullptr}, {side * 1.3f, false}, {side * 0.95f, false}}; // a side that is asked for goes before a free view
    tries.insert(tries.end(), {{-side * 0.95f, false}, {-side * 1.3f, false}, {side * nearest, true}, {-side * 0.95f, true}});
    for (const Try& t : tries)
    {
        const Vec3 eye{knot.x + out * std::sin(back + t.turn), knot.y + up, knot.z + out * std::cos(back + t.turn)};
        Vec3 inside = eye;
        if ((t.anybody || !cutsIn(eye)) && GlidesTo(from, eye) && m_moments.PushOut(inside, 0.3f, m_gpu.models.Target().state) <= 0.0f)
        {
            const CameraPose pose = LookAt(eye, {knot.x, knot.y - 0.1f, knot.z});
            m_knotYaw = pose.yaw;
            m_shot.Start(pose, 0.6f, hold, 0.6f);
            m_shot.KeepHer();
            m_handsSeen = true;
            return true;
        }
    }
    return false;
}

void TownSession::BeginLantern(const Vec3& feet)
{
    const town::ThingDef* thing = DoorLanternOf(m_town);
    if (thing == nullptr)
    {
        return;
    }
    // its handle is where she stands before the hook
    m_lanternWork.Begin(RingOf(thing->boxes.front()), RingOf(thing->boxes.back()), thing->handle, feet, m_player.GetSettings().strollSpeed);
}

void TownSession::ChangeLine(const Vec3& feet)
{
    const tie::Line* held = m_scene.Ties().Held();
    const std::string from = held != nullptr ? held->Tied(m_scene.Progress(), m_scene.Moment()).name : std::string();
    const tie::Act act = m_scene.Ties().Use(feet, m_scene.Moment(), m_scene.Progress());
    if (act == tie::Act::Tie && held->Tied(m_scene.Progress(), m_scene.Moment()).name == from)
    {
        SayOfLine("TIED WHERE IT WAS: NOTHING IS CHANGED"); // the hands and the sound are the same as for a new place
    }
    if (act != tie::Act::None)
    {
        struct Done
        {
            const char* sound;
            const char* word;
        };
        const Done done = act == tie::Act::Untie    ? Done{"untie", "a line untied"}
                          : act == tie::Act::Tie    ? Done{"tie", "a line tied"}
                          : act == tie::Act::TakeUp ? Done{"untie", "a line picked up"}
                          : act == tie::Act::Hang   ? Done{"lamp_hung", "the lantern hung under the eaves"}
                                                    : Done{"put_down", "a thing changed for another"};
        m_sound.Play(done.sound);
        m_justTied = true; // WHY after untying too: "tie" offered at the pole she has just freed looked as if she had tied it back herself
        DL_LOG_INFO("Stage", "%s in the %s", done.word, day::MomentWord(m_scene.Moment()));
    }
}

Vec3 TownSession::Hand() const
{
    const Vec3 feet = m_player.Feet();
    const float sy = std::sin(m_avatarYaw);
    const float cy = std::cos(m_avatarYaw);
    return {feet.x + sy * 0.40f + cy * 0.25f, feet.y + 1.3f, feet.z + cy * 0.40f - sy * 0.25f};
}

void TownSession::CarryLantern(const Vec3& feet, bool seen, float dt)
{
    const town::ThingDef* thing = DoorLanternOf(m_town);
    const bool inHand = m_lanternWork.Moves();
    const bool settles = !inHand && !m_lanternSwing.Still() && m_things.IsOpen(kDoorLantern) && !m_gpu.models.Switching();
    if (thing == nullptr || (!inHand && !settles))
    {
        m_lanternSwing.Rest();
        m_things.Carry("", nullptr, m_moments);
        return;
    }
    Vec3 ring = RingOf(thing->boxes.back());
    if (inHand)
    {
        Vec3 fist{};
        seen = seen && m_gpu.PlayerGrip(feet, m_avatarYaw, fist);
        ring = m_lanternWork.Ring(fist);
    }
    if (inHand && !seen)
    {
        m_lanternSwing.Rest(); // no hand to hang from
        m_things.Carry(kDoorLantern, nullptr, m_moments);
        return;
    }
    m_lanternSwing.Update(dt, ring);
    m_lanternAt = {ring.x, ring.y - thing->boxes.front().half.y, ring.z};
    m_things.Carry(kDoorLantern, &m_lanternAt, m_moments, m_lanternSwing.Lean());
}

void TownSession::LightDoorLantern()
{
    if (const town::ThingDef* thing = DoorLanternOf(m_town))
    {
        const bool hangs = m_things.IsOpen(kDoorLantern);
        const Vec3 middle = m_lanternWork.Moves() ? m_lanternAt : (hangs ? thing->boxes.back() : thing->boxes.front()).centre;
        const unsigned burns = scene::kEvening | scene::kFestival | (hangs ? scene::kStorm : 0u);
        town::DoorLantern({middle.x, middle.y - 0.02f, middle.z}, burns, m_movingLamps); // the flame: favours.py _open_lantern
    }
}

Vec3 TownSession::LineHand(const Vec3& feet, float dt)
{
    // UNITS: seconds until the other hand is up beside the first (render/HoldPose.h kSeconds); sooner as she turns with the line behind her
    const float meet = m_lineTrails ? 0.1f : 0.2f;
    constexpr float kChangeSeconds = 0.1f; // UNITS: seconds from hand to hand
    const tie::Line* held = m_scene.Ties().Held();
    const tie::Line* line = held;
    bool toRight = m_lineToRight;
    const bool onPost = line == nullptr || (m_knotWork.WorksOn(m_knotWork.Knot()) && m_knotWork.Wound() > 0.0f);
    if (onPost)
    {
        toRight = true; // the right one has gone round the post
        m_lineTrails = false;
    }
    else
    {
        const float dx = line->end.x - feet.x;
        const float dz = line->end.z - feet.z;
        const float away = std::max(std::hypot(dx, dz), 0.01f);
        const float side = (dx * std::cos(m_avatarYaw) - dz * std::sin(m_avatarYaw)) / away;
        const float ahead = (dx * std::sin(m_avatarYaw) + dz * std::cos(m_avatarYaw)) / away;
        // WHY down at her side: from a hand before her chest a line that ends behind her went through her
        m_lineTrails = ahead < (m_lineTrails ? -0.2f : -0.5f);
        const float least = m_lineTrails ? 0.08f : 0.3f; // straight ahead it stays where it is; behind, the other side is across her back
        toRight = side > least || (side > -least && toRight);
    }
    m_lineWaits = toRight == m_lineToRight ? m_lineWaits + dt : 0.0f;
    m_lineToRight = toRight;
    if (onPost || m_lineWaits >= meet)
    {
        m_lineRight += std::clamp((toRight ? 1.0f : 0.0f) - m_lineRight, -dt / kChangeSeconds, dt / kChangeSeconds);
    }
    Vec3 left = Hand();
    Vec3 right = left;
    m_gpu.PlayerHand(feet, m_avatarYaw, false, left);
    m_gpu.PlayerHand(feet, m_avatarYaw, true, right);
    constexpr float kLeaveSeconds = 0.15f; // UNITS: seconds from the post to the hand and back. TUNE: 0.1 .. 0.3
    m_lineAtPost += std::clamp((onPost ? 1.0f : 0.0f) - m_lineAtPost, -dt / kLeaveSeconds, dt / kLeaveSeconds);
    const auto between = [](const Vec3& a, const Vec3& b, float t) { return Vec3{a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t}; };
    return between(between(left, right, m_lineRight), m_knotWork.Knot(), m_lineAtPost);
}

wind::Air TownSession::AirNow() const
{
    const LightingSet& set = m_gpu.models.LightingOf(m_gpu.models.Target());
    return {set.windStrength, set.wind * 3.14159265f / 180.0f, m_gpu.models.Time()};
}

int TownSession::AddLines(scene::SceneObject* table, int count, const Vec3* hand) const
{
    const tie::Ties& ties = m_scene.Ties();
    for (const tie::Line& line : ties.All())
    {
        // each moment for its own states: during a ripple two are on the screen. Of the bunting the storm leaves nothing; a rope that held
        // is there in the night as it was tied, so what she did is seen again
        if (line.placed && line.InVain(m_scene.Progress()) && !line.torn.empty())
        {
            const tie::Place& place = line.Tied(m_scene.Progress(), day::Moment::Night);
            const unsigned night = 1u << scene::SceneryOf(day::Moment::Night).state;
            count = town::AddFallen(place.knot, line.torn, night, m_gpu.models.Time(), table, count, kDrawCapacity, false);
            count = town::AddKnot(place.knot, line.torn.front(), place.post, night, m_gpu.models.Time(), table, count, kDrawCapacity, 1.0f);
        }
        for (const day::Moment moment : {day::Moment::Noon, day::Moment::Evening, day::Moment::Night})
        {
            if (line.placed && !line.bare && (moment != day::Moment::Night || line.Kept(m_scene.Progress())))
            {
                const bool held = hand != nullptr && ties.Held() == &line && moment == m_scene.Moment();
                if (!held && line.Lies(m_scene.Progress(), moment))
                {
                    count = town::AddFallen(line.end, line.fallen, 1u << scene::SceneryOf(moment).state, m_gpu.models.Time(), table, count, kDrawCapacity);
                    continue;
                }
                const tie::Place& place = line.Tied(m_scene.Progress(), moment);
                const Vec3 to = held ? *hand : ties.KnotIn(place, m_scene.Progress(), moment);
                const unsigned states = 1u << scene::SceneryOf(moment).state;
                count = town::AddBunting(line.end, to, states, AirNow(), table, count, kDrawCapacity, line.Saves() == nullptr);
                // the turns come and go with her hand as it goes round the post
                const bool here = moment == m_scene.Moment();
                if (!held)
                {
                    const float made = here && m_knotWork.WorksOn(to) ? 1.0f - m_knotWork.Wound() : 1.0f;
                    count = town::AddKnot(to, line.end, place.post, states, m_gpu.models.Time(), table, count, kDrawCapacity, made);
                }
                else if (m_knotWork.WorksOn(m_knotWork.Knot()))
                {
                    count = town::AddKnot(m_knotWork.Knot(), line.end, m_knotWork.Post(), states, m_gpu.models.Time(), table, count, kDrawCapacity, m_knotWork.Wound());
                }
            }
        }
    }
    return count;
}

float TownSession::AtEye() const
{
    const float held = m_eyeHeld * m_eyeHeld * (3.0f - 2.0f * m_eyeHeld);
    return std::max(m_scene.Camera().Raised(), held);
}

Focus TownSession::FocusNow(const std::vector<cast::Placed>& people) const
{
    const Vec3 eye = m_camera.Position();
    const Vec3 look = m_camera.Forward();
    const auto depth = [&](float x, float y, float z)
    {
        return (x - eye.x) * look.x + (y - eye.y) * look.y + (z - eye.z) * look.z;
    };
    constexpr float kHead = 1.4f; // UNITS: metres over the feet
    if (m_shot.Active() && m_shot.Reach() > 0.0f)
    {
        // whoever belongs to the scene is sharp: at the studio's door the shot looks at the one who knocks, and Sora stands behind the leaf
        constexpr float kWith = 2.5f; // UNITS: metres behind the point the shot looks at
        float metres = m_shot.Reach();
        for (const cast::Placed& p : people)
        {
            const float at = depth(p.feet.x, p.feet.y + kHead, p.feet.z);
            metres = at < m_shot.Reach() + kWith ? std::max(metres, at) : metres;
        }
        return {metres, m_shot.Weight() * CloseShare(m_shot.Reach())};
    }
    if (m_talkView.Between() < 0.01f || AtEye() > 0.0f)
    {
        return {};
    }
    // a talk: sharp as far as the farther one of the two
    const Vec3 her = m_player.Feet();
    return {std::max(depth(her.x, her.y + kHead, her.z),
                     depth(her.x + 2.0f * m_talkView.By().x, her.y + kHead, her.z + 2.0f * m_talkView.By().z)),
            m_talkView.Between()};
}

void TownSession::PutBody(const ScenePlay::Place& at)
{
    m_look.Stop();
    m_viewPut = true;
    m_player.Place({at.feet.x, at.feet.y + m_player.GetSettings().eyeHeight, at.feet.z});
    m_camera.SetPose(m_player.Eye(), at.yaw, at.pitch);
    m_eyeFollow.Reset(m_player.Eye().y);
    m_groundFollow.Reset(m_player.Eye().x, m_player.Eye().z);
    m_avatarYaw = at.yaw;
    m_wayBack.Begin(at.feet);
    m_landDip = 0.0f;
    m_boom = 0.0f; // the camera moves out behind her again from her eye
    m_over = 0.0f;
    m_finderWarm = 0.0f;
    m_pull = 0.0f;
    m_rise = 0.0f;
    m_swing = 0.0f;
    m_gaitSpeed = 0.0f;
    m_skinSpeed = 0.0f;
    m_gpu.playerLean.Restart();
    m_gpu.playerSprings.Reset();
}

std::string TownSession::VainTry(const tie::Line* held, day::Moment left) const
{
    const day::Day& day = m_scene.Progress();
    if (!m_story)
    {
        return {};
    }
    std::string scene;
    if (!day.Has("stair") && !day.Has(kCrateTold) && m_things.IsOpen(kAppleCrate))
    {
        scene = kCrateScene;
    }
    for (const tie::Line& line : m_scene.Ties().All())
    {
        const bool moved = !line.bare && !line.places.empty() && day.Where(line.name, day::Moment::Evening) == line.places.back().name;
        if (!day.Has("aerial") && (&line == held || (scene.empty() && moved)))
        {
            scene = tie::VainScene(line.name, &line == held, left);
        }
        if (scene.empty() && line.placed && line.InVain(day) && !day.Has(kLeeTold))
        {
            scene = line.name + kLee;
        }
    }
    return m_beats.Find(scene) != nullptr ? scene : std::string();
}

void TownSession::ShowSaved()
{
    const std::set<std::string>& now = m_scene.Progress().Flags();
    if (m_beat.Playing() || m_shot.Active())
    {
        return; // one scene after the other
    }
    if (const beats::Sequence* saved = beats::NextSaved(m_beats, now, m_nightFlags))
    {
        ShowInNight(*saved);
        DL_LOG_INFO("Stage", "seen in the night: %s", saved->name.c_str());
    }
}

} // namespace dl
