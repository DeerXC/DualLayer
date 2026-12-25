// Cast.cpp - the people drawn as models (app/Cast.h).
#include "app/Cast.h"

#include "core/Log.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <iterator>
#include <utility>

namespace dl
{

namespace
{

constexpr float kMixSeconds = 0.30f; // UNITS: seconds from one clip to the next. TUNE: 0.2 .. 0.5
constexpr float kJump = 0.6f;        // UNITS: metres in one frame: another place, not a step
constexpr float kWalks = 0.25f;      // UNITS: m/s: from here on the figure walks
constexpr float kLives = 25.0f;       // UNITS: metres from the eyes: farther off a figure is under 60 pixels tall and keeps its pose. WHY: a skirt costs the CPU 0.5 to 1 ms
constexpr float kAttends = 2.5f;    // UNITS: metres: who has Nagi this near looks at her (stand::HeadTurn) and begins no act of their own
constexpr float kSingerEyes = 1.45f; // UNITS: metres over Suzu's feet
constexpr float kPhotoHigh = 1.05f; // UNITS: metres over the feet: the hand that holds a photo out
constexpr float kArmDown = 1.2217f;  // UNITS: radians: a model without clips stands with its arms down
constexpr float kElbowBend = 0.2094f;

Affine PlacedAt(const Vec3& feet, float yaw)
{
    const float up[3] = {0.0f, 1.0f, 0.0f};
    Affine placed = RotationAxis(up, yaw);
    placed.m[3][0] = feet.x;
    placed.m[3][1] = feet.y;
    placed.m[3][2] = feet.z;
    return placed;
}

float Apart(const Vec3& a, const Vec3& b)
{
    return std::sqrt((a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y) + (a.z - b.z) * (a.z - b.z));
}

/// UNITS: seconds of one round of a loop, whose last frame runs on into its first.
float LoopSeconds(const SkinClip& loop)
{
    return static_cast<float>(std::max(loop.frames, 1)) / loop.fps;
}

/// The most a lock and a sleeve swing from their rest. Without it a ponytail stood out sideways after its owner bent down.
void HoldSprings(SkinModel& model)
{
    constexpr float kRoot = 0.28f;   // UNITS: radians, 16 degrees, as [motion] hair_swing of the traveller
    constexpr float kTip = 0.38f;    // UNITS: radians, 22 degrees, hair_swing_tip
    constexpr float kSleeve = 0.61f; // UNITS: radians, 35 degrees: a wide sleeve hangs from a raised arm
    for (SkinSpring& spring : model.springs)
    {
        for (std::size_t n = 0; n < spring.joints.size(); ++n)
        {
            float& most = spring.joints[n].swingMost;
            most = spring.name == "Hair" ? (n == 0 ? kRoot : kTip) : spring.name == "TopsUpperArm" ? kSleeve : most;
        }
    }
}

} // namespace

bool Cast::Playing::MoveOn(float metres, float dt)
{
    if (act != nullptr)
    {
        actSeconds += dt;
        const float over = actSeconds - static_cast<float>(act->frames - 1) / act->fps;
        if (over >= 0.0f)
        {
            act = nullptr;
            cycle = over / LoopSeconds(*loop); // back in the loop at its start
        }
        return false;
    }
    const bool walks = loop->loopMetres > 0.0f;
    const float on = cycle + (walks ? metres / loop->loopMetres : dt / LoopSeconds(*loop));
    cycle = on - std::floor(on);
    return !walks && on >= 1.0f;
}

ClipPose Cast::Playing::Pose(std::size_t joints) const
{
    return act != nullptr ? SampleClipAt(*act, actSeconds * act->fps, joints) : SampleClip(*loop, cycle, joints);
}

void Cast::Init(Models& models, const std::vector<cast::Member>& members)
{
    m_actors.clear();
    unsigned seed = 11; // the figures do not blink together
    for (const cast::Member& member : members)
    {
        const auto loaded = std::find_if(m_actors.begin(), m_actors.end(), [&](const Actor& a) { return a.file == member.file; });
        if (loaded != m_actors.end())
        {
            loaded->names.push_back(member.name);
            continue;
        }
        SkinModel model;
        std::string error;
        if (!ReadSkinModel(member.file, model, error))
        {
            // an error when the file is there: it was cooked for another version of the game (see Gpu::LoadTraveller)
            log::Write(std::filesystem::exists(member.file) ? log::Level::Error : log::Level::Info, "Cast", "%s is a placeholder: %s",
                       member.name.c_str(), error.c_str());
            continue;
        }
        m_actors.emplace_back();
        Actor& actor = m_actors.back();
        actor.names = {member.name};
        actor.file = member.file;
        actor.open = member.open;
        actor.glad = member.glad;
        actor.gladness = member.gladness;
        actor.model = std::move(model);
        actor.hips = FindJoint(actor.model, "hips");
        if (BuildSkirt(actor.model, "Skirt", actor.skirt, error))
        {
            RemoveSprings(actor.model, "Skirt");
        }
        else
        {
            actor.skirt = SkirtMesh{};
        }
        RemoveSprings(actor.model, "Bust"); // as the player's (Gpu.cpp)
        HoldSprings(actor.model);
        if (!ReadSkinClips(member.file.substr(0, member.file.size() - 4) + ".dla", actor.model, actor.clips, error))
        {
            DL_LOG_INFO("Cast", "%s stands without a clip: %s", member.name.c_str(), error.c_str());
            actor.clips.clear();
        }
        // the scenes keyed for two have a file of their own (tools/skin/keyed.py data/motion/embrace_*.toml); most figures have none
        std::vector<SkinClip> scenes;
        if (ReadSkinClips(member.file.substr(0, member.file.size() - 4) + "_scenes.dla", actor.model, scenes, error))
        {
            actor.clips.insert(actor.clips.end(), std::make_move_iterator(scenes.begin()), std::make_move_iterator(scenes.end()));
        }
        const int first = models.AddSkinnedModel(actor.model, "Models.Skinned.Cast");
        if (first < 0)
        {
            DL_LOG_ERROR("Cast", "%s is a placeholder: the GPU did not take the model", member.name.c_str());
            m_actors.pop_back();
            continue;
        }
        for (std::size_t i = 0; i < actor.seats.size(); ++i)
        {
            Seat& seat = actor.seats[i];
            seat.index = i == 0 ? first : models.CopySkinnedModel(first);
            models.SetSkinnedShown(seat.index, i == kPhotoSeat ? Models::Shown::InPhotos : Models::Shown::InTheWorld);
            models.SetSkinnedClothSpan(seat.index, actor.skirt.rest);
            models.SetSkinnedOutline(seat.index, member.name == "nagi"); // DESIGN 6.7
            seat.look.Set(actor.model, LookSettings{});
            seat.gaze = CharacterGaze(actor.model);
            seat.face = CharacterFace(actor.model, seed++);
            models.SetSkinnedPose(seat.index, {0.0f, 0.0f, 0.0f}, 0.0f, 0u, {});
        }
        DL_LOG_INFO("Cast", "%s: %s, %zu vertices, %zu clips, %s", member.name.c_str(), member.file.c_str(), actor.model.vertices.size(),
                    actor.clips.size(), actor.skirt.vertexCount > 0 ? "a skirt over the legs" : "no skirt of its own");
    }
}

Cast::Actor* Cast::Find(const std::string& name)
{
    const auto at = std::find_if(m_actors.begin(), m_actors.end(), [&](const Actor& a) { return std::find(a.names.begin(), a.names.end(), name) != a.names.end(); });
    return at != m_actors.end() ? &*at : nullptr;
}

bool Cast::Has(const std::string& name) const
{
    return std::any_of(m_actors.begin(), m_actors.end(), [&](const Actor& a) { return std::find(a.names.begin(), a.names.end(), name) != a.names.end(); });
}

void Cast::Say(const std::string& name, talk::Face face)
{
    if (Actor* actor = Find(name); actor != nullptr)
    {
        actor->said = face;
        actor->talks = true;
    }
}

void Cast::ClearView(Models& models, const Vec3& eye, const Vec3& her, bool follows, float dt)
{
    constexpr float kEase = 12.0f; // UNITS: 1 / seconds: gone or back in about a quarter of a second. TUNE: 8 .. 20
    for (Actor& actor : m_actors)
    {
        for (std::size_t i = 0; i < kWorldSeats; ++i)
        {
            Seat& s = actor.seats[i];
            const float wanted = follows && s.taken ? cast::SeenShare(eye, her, s.root) : 1.0f;
            s.seen += (wanted - s.seen) * (1.0f - std::exp(-kEase * dt));
            models.SetSkinnedSeen(s.index, s.seen);
        }
    }
}

void Cast::Soak(Models& models, float rain, const std::function<bool(const Vec3&)>& roofed, bool anew, float dt)
{
    for (Actor& actor : m_actors)
    {
        for (std::size_t i = 0; i < kWorldSeats; ++i)
        {
            Seat& s = actor.seats[i];
            if (!s.taken)
            {
                s.wet = -1.0f;
                continue;
            }
            const bool under = rain > 0.0f && roofed(s.root); // WHY first: on a dry day nobody's roof is looked for
            s.wetBefore = anew ? std::max(s.wet, 0.0f) : s.wetBefore;
            s.wet = anew || s.wet < 0.0f ? SettledWet(rain, under) : SoakedWet(s.wet, rain, under, dt, models.Wetting());
            models.SetSkinnedWet(s.index, s.wet, s.wetBefore);
        }
    }
}

Vec3 Cast::FeetOf(const cast::Placed& p)
{
    if (const Actor* actor = Find(p.name); actor != nullptr)
    {
        for (std::size_t i = 0; i < kWorldSeats; ++i)
        {
            const Seat& s = actor->seats[i];
            if (s.taken && s.posed && Apart(s.feet, p.feet) < 0.01f)
            {
                return s.root;
            }
        }
    }
    return p.feet;
}

const SkinClip* Cast::ClipFor(const Actor& actor, std::initializer_list<const char*> names)
{
    for (const char* name : names)
    {
        for (const SkinClip& clip : actor.clips)
        {
            if (clip.name == name)
            {
                return &clip;
            }
        }
    }
    const auto idle = std::find_if(actor.clips.begin(), actor.clips.end(), [](const SkinClip& clip) { return clip.name.rfind("idle", 0) == 0; });
    return idle != actor.clips.end() ? &*idle : nullptr;
}

void Cast::Place(Models& models, const std::vector<cast::Placed>& people, const Vec3& seenFrom, unsigned now, float dt)
{
    const auto start = std::chrono::steady_clock::now();
    for (Actor& actor : m_actors)
    {
        for (std::size_t i = 0; i < kWorldSeats; ++i)
        {
            actor.seats[i].taken = false;
        }
    }
    for (const cast::Placed& one : people)
    {
        Actor* actor = Find(one.name);
        if (actor == nullptr)
        {
            continue;
        }
        cast::Placed p = one;
        Vec3 looksAt = seenFrom;
        p.attends = Apart(p.feet, seenFrom) < kAttends;
        if (const cast::Placed* singer = cast::HeardBy(one, people); singer != nullptr)
        {
            p.listens = true;
            if (p.headTurn == 0.0f) // Nagi is not near: the head goes to who sings
            {
                p.looks = true;
                looksAt = {singer->feet.x, singer->feet.y + kSingerEyes, singer->feet.z};
                p.headTurn = std::remainder(std::atan2(looksAt.x - p.feet.x, looksAt.z - p.feet.z) - p.yaw, 6.2831853f);
            }
        }
        // the free seat nearest to the place: the one of the last frame, when they were there then
        Seat* seat = nullptr;
        for (std::size_t i = 0; i < kWorldSeats; ++i)
        {
            Seat& s = actor->seats[i];
            if (!s.taken && (seat == nullptr || Apart(s.feet, p.feet) < Apart(seat->feet, p.feet)))
            {
                seat = &s;
            }
        }
        if (seat == nullptr)
        {
            continue;
        }
        seat->taken = true;
        if (((p.states & now) != 0 && Apart(p.feet, seenFrom) < kLives) || !seat->posed || Apart(seat->feet, p.feet) > kJump)
        {
            Pose(models, *actor, *seat, p, looksAt, dt);
            ++m_posed;
        }
        else // far off or in another moment: the pose is kept, the place goes on (Sora walks away at noon)
        {
            seat->root = {p.feet.x + seat->root.x - seat->feet.x, p.feet.y + seat->root.y - seat->feet.y, p.feet.z + seat->root.z - seat->feet.z};
            seat->feet = p.feet;
            seat->yaw = p.yaw;
        }
        models.SetSkinnedPose(seat->index, {seat->root.x, seat->root.y, seat->root.z}, seat->yaw, p.states, seat->skin);
    }
    for (Actor& actor : m_actors)
    {
        actor.said = talk::Face::Neutral;
        actor.talks = false;
        for (std::size_t i = 0; i < kWorldSeats; ++i)
        {
            Seat& s = actor.seats[i];
            if (!s.taken)
            {
                models.SetSkinnedPose(s.index, {s.feet.x, s.feet.y, s.feet.z}, s.yaw, 0u, s.skin);
            }
        }
    }
    m_ms += std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
    if (m_posed >= 600)
    {
        DL_LOG_INFO("Cast", "a figure in motion: %.4f ms on the CPU", m_ms / m_posed);
        m_ms = 0.0;
        m_posed = 0;
    }
}

void Cast::PlaceInPhoto(Models& models, const std::vector<cast::Placed>& people, const Vec3& seenFrom)
{
    for (Actor& actor : m_actors)
    {
        Seat& seat = actor.seats[kPhotoSeat];
        const auto p = std::find_if(people.begin(), people.end(), [&](const cast::Placed& one) { return Find(one.name) == &actor; });
        if (p != people.end())
        {
            seat.posed = false; // still, as a photo is: nothing swings on from the photo before
            Pose(models, actor, seat, *p, seenFrom, 0.0f);
        }
        models.SetSkinnedPose(seat.index, {seat.root.x, seat.root.y, seat.root.z}, seat.yaw, p != people.end() ? p->states : 0u, seat.skin);
    }
}

void Cast::MaybeAct(const Actor& actor, Seat& seat, bool listens)
{
    const auto find = [&](const std::string& of, int number)
    { return std::find_if(actor.clips.begin(), actor.clips.end(), [&](const SkinClip& c) { return c.name == of + "_" + std::to_string(number); }); };
    const std::string of = listens && find("listen", 1) != actor.clips.end() ? "listen" : seat.plays.now.loop->name;
    int acts = 0;
    while (find(of, acts + 1) != actor.clips.end())
    {
        ++acts;
    }
    if (const int next = seat.acts.Next(acts); next > 0)
    {
        seat.plays.now.act = &*find(of, next);
        seat.plays.now.actSeconds = seat.plays.now.cycle * LoopSeconds(*seat.plays.now.loop); // what the frame went past the end of the round
    }
}

bool Cast::PoseScene(const Actor& actor, Seat& seat, const cast::Placed& p, ClipPose& pose)
{
    const auto find = [&](const std::string& name)
    { return std::find_if(actor.clips.begin(), actor.clips.end(), [&](const SkinClip& c) { return c.name == name; }); };
    const auto loop = find(p.scene);
    if (p.scene.empty() || loop == actor.clips.end())
    {
        return false;
    }
    const auto in = find(p.scene + "_in");
    const bool leads = in != actor.clips.end();
    const cast::SceneAt at = cast::SceneTime(seat.sceneSeconds, leads ? static_cast<float>(in->frames - 1) / in->fps : 0.0f,
                                             static_cast<float>(loop->frames) / loop->fps);
    const std::size_t joints = actor.model.joints.size();
    pose = at.in ? SampleClipAt(*in, at.seconds * in->fps, joints)
                 : SampleClip(*loop, at.seconds * loop->fps / static_cast<float>(loop->frames), joints);
    const float ahead = leads ? ValueAt(in->travel, at.in ? at.seconds * in->fps : static_cast<float>(in->frames - 1)) : 0.0f;
    seat.root = {p.feet.x + ahead * std::sin(p.yaw), p.feet.y, p.feet.z + ahead * std::cos(p.yaw)};
    return true;
}

void Cast::Pose(Models& models, Actor& actor, Seat& seat, const cast::Placed& p, const Vec3& herEyes, float dt)
{
    const Vec3 seenFrom = p.watches ? p.watched : herEyes;
    const float moved = std::hypot(p.feet.x - seat.feet.x, p.feet.z - seat.feet.z);
    const bool fresh = !seat.posed || Apart(seat.feet, p.feet) > kJump || seat.scene != p.scene;
    if (fresh)
    {
        seat.springs.Reset();
        seat.skirt.Reset();
        seat.plays.Clear();
        seat.acts = cast::ActClock(p.name);
        seat.speed = 0.0f;
    }
    else if (dt > 0.0f)
    {
        seat.speed += (moved / dt - seat.speed) * std::min(1.0f, 8.0f * dt);
    }
    seat.posed = true;
    seat.feet = p.feet;
    seat.root = p.feet;
    seat.yaw = p.yaw;
    seat.sceneSeconds = fresh ? 0.0f : seat.sceneSeconds + dt;
    seat.scene = p.scene;

    const char* still = cast::ClipOf(p.idle, false);
    const SkinClip* wanted = seat.speed > kWalks ? ClipFor(actor, {"walk"}) : ClipFor(actor, {cast::ClipOf(p.idle, actor.talks), still, "stand"});
    seat.plays.To({wanted, wanted != nullptr && wanted->loopMetres > 0.0f ? 0.0f : cast::PhaseOf(p.name)});
    const float way = p.yaw + p.headTurn;
    const float away = std::hypot(seenFrom.x - p.feet.x, seenFrom.z - p.feet.z);
    const float reach = p.reads ? 0.5f * away : away; // the photo is held out half way between the two
    const float high = p.reads ? p.feet.y + kPhotoHigh : seenFrom.y;
    const Vec3 seen{p.feet.x + reach * std::sin(way), high, p.feet.z + reach * std::cos(way)};
    std::vector<Affine> turns;
    ClipPose keyed;
    const bool inScene = PoseScene(actor, seat, p, keyed);
    if (inScene && fresh)
    {
        // read by tools/playthrough.py: without the file of its clips the figure only stands there, and nothing else says so
        DL_LOG_INFO("Cast", "%s plays the scene %s", p.name.c_str(), p.scene.c_str());
    }
    bool looks = p.looks && !inScene; // a keyed scene turns the heads itself
    if (inScene)
    {
        turns = PoseTurns(actor.model, keyed, actor.hips);
    }
    else if (seat.plays.now.loop != nullptr)
    {
        const std::size_t joints = actor.model.joints.size();
        const float metres = fresh ? 0.0f : moved;
        if (seat.plays.now.MoveOn(metres, dt) && !p.attends)
        {
            MaybeAct(actor, seat, p.listens);
        }
        looks = looks && (seat.plays.now.act == nullptr || p.listens); // an act has a look of its own; who listens keeps the eyes on the singer
        ClipPose pose = seat.plays.now.Pose(joints);
        if (seat.plays.Mixes())
        {
            const float share = seat.plays.MoveOn(dt, kMixSeconds);
            seat.plays.before.MoveOn(metres, dt);
            pose = BlendPoses(seat.plays.before.Pose(joints), pose, share);
        }
        const float target[3] = {reach * std::sin(p.headTurn), high - p.feet.y, reach * std::cos(p.headTurn)}; // model space
        seat.look.Update(looks ? target : nullptr, pose.rise, fresh ? 10.0f : dt);
        seat.look.Apply(actor.model, pose);
        turns = PoseTurns(actor.model, pose, actor.hips);
    }
    else
    {
        turns = RelaxedPose(actor.model, kArmDown, kElbowBend);
    }
    const Affine placed = PlacedAt(seat.root, p.yaw);
    const float eyes[3] = {seen.x, seen.y, seen.z};
    seat.gaze.Apply(actor.model, turns, placed, looks ? eyes : nullptr);
    seat.springs.Update(actor.model, turns, placed, dt);
    seat.skin = SkinMatrices(actor.model, turns);
    if (actor.skirt.vertexCount > 0)
    {
        seat.skirt.Update(actor.skirt, actor.model, seat.skin, placed, dt, models.SkirtLook());
        models.SetSkinnedCloth(seat.index, actor.skirt.firstVertex, actor.skirt.vertexCount, seat.skirt.Drawn());
    }
    const talk::Expression said = talk::ExpressionOf(actor.said, actor.open);
    if (actor.said == talk::Face::Neutral && p.glad && !actor.glad.empty())
    {
        seat.face.SetFace(actor.glad, actor.gladness);
    }
    else if (actor.said == talk::Face::Neutral && p.calm)
    {
        seat.face.SetFace("relaxed", cast::CalmOf(p.name));
    }
    else
    {
        seat.face.SetFace(said.name, said.weight);
    }
    if (seat.face.Advance(dt))
    {
        SumMoves(actor.model, seat.face.Weights(), m_moves);
        models.SetSkinnedMoves(seat.index, m_moves);
    }
}

} // namespace dl
