// Cast.cpp - the people drawn as models (app/Cast.h).
#include "app/Cast.h"

#include "core/Log.h"
#include "core/ParallelFor.h"
#include "scene/BeatPlaces.h"
#include "scene/Rounds.h"
#include "scene/Stands.h"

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

constexpr float kJump = 0.6f;        // UNITS: metres in one frame: another place, not a step
constexpr float kWalks = 0.25f;      // UNITS: m/s: from here on the figure walks
constexpr float kEyes = 1.45f;       // UNITS: metres over the feet of another one of the people
constexpr float kToOther = 1.05f;    // UNITS: radians: how far one turns to who stands beside them. WHY a limit: some stand shoulder to shoulder
constexpr float kEyesFollow = 0.08f; // UNITS: seconds: the time constant of the eyes; the head's is 0.3. WHY quicker: the eyes are there first. TUNE: 0.05 .. 0.15
constexpr float kTreads = 0.12f;     // UNITS: seconds: the time constant the feet of a walker are taken hold of with, and left. TUNE: 0.08 .. 0.2
constexpr float kAtOnce = 10.0f;     // UNITS: seconds, long enough for a head and eyes that have just come to be there at once
constexpr float kAnswers = 1.0f;     // UNITS: seconds from a question to its answer. TUNE: 0.7 .. 1.4
constexpr float kJoinsFirst = 0.10f; // UNITS: seconds after the first of those who listen: the next ones join in, each at
constexpr float kJoinsLast = 0.50f;  //        a time of their own between these two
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

/// How far round from the body at `feet`, which faces `yaw`, the point `at` is. UNITS: radians, positive to the right
float TurnTo(const Vec3& feet, float yaw, const Vec3& at)
{
    return std::remainder(std::atan2(at.x - feet.x, at.z - feet.z) - yaw, 6.2831853f);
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

/// What the wind takes along of a figure in wide sleeves (SpringBones.h SkinSpring::air); the springs of the others know no air.
void OpenToTheAir(SkinModel& model)
{
    constexpr float kHair = 0.006f;   // a third of [motion] hair_air of the traveller: with more the locks were blown into the open sleeves
    constexpr float kRibbon = 0.010f; // the ends of a bow: as heavy as the cloth they lie on: lighter, they stood off the skirt like sticks. TUNE: 0.005 .. 0.02
    constexpr float kBends = 0.40f;   // UNITS: radians, 23 degrees a joint, three of them
    for (SkinSpring& spring : model.springs)
    {
        spring.air = spring.name == "Hair" ? kHair : spring.name == "Ribbon" ? kRibbon : 0.0f;
        for (std::size_t n = 0; spring.name == "Ribbon" && n < spring.joints.size(); ++n)
        {
            spring.joints[n].swingMost = kBends;
        }
    }
}

/// What the files of one figure hold.
struct Files
{
    const cast::Member* member = nullptr; ///< BORROWED: the first of those who share the file
    SkinModel model;
    SkirtMesh skirt; ///< no vertices: the springs swing it
    SleeveMesh sleeves;
    std::vector<SkinClip> clips;
    std::vector<held::Thing> things; ///< the figure is to hold; those it cannot are taken out
    std::string error;  ///< why there is no model; empty: there is one
    std::string noClip; ///< why it stands without a clip
    std::string noThing; ///< why it does not hold one
};

/// Reads the files of `read.member`. Several run at once (Cast::Init), so it writes nothing but `read` and no line of the log.
void ReadFiles(Files& read)
{
    const std::string& file = read.member->file;
    if (!ReadSkinModel(file, read.model, read.error))
    {
        read.error = read.error.empty() ? "it cannot be read" : read.error;
        return;
    }
    read.error.clear();
    std::string error;
    if (BuildSkirt(read.model, "Skirt", read.skirt, error))
    {
        RemoveSprings(read.model, "Skirt");
    }
    else
    {
        read.skirt = SkirtMesh{};
    }
    if (!BuildSleeves(read.model, read.sleeves, error))
    {
        read.sleeves = SleeveMesh{};
    }
    RemoveSprings(read.model, "SleeveLeft"); // they only tell where the sleeves are
    RemoveSprings(read.model, "SleeveRight");
    RemoveSprings(read.model, "Bust"); // as the player's (Gpu.cpp)
    HoldSprings(read.model);
    if (read.sleeves.vertexCount > 0)
    {
        OpenToTheAir(read.model);
    }
    std::erase_if(read.things, [&](held::Thing& thing) { return !held::Attach(read.model, thing, read.noThing); });
    const std::string stem = file.substr(0, file.size() - 4);
    if (!ReadSkinClips(stem + ".dla", read.model, read.clips, read.noClip))
    {
        read.noClip = read.noClip.empty() ? "it cannot be read" : read.noClip;
        read.clips.clear();
    }
    else
    {
        read.noClip.clear();
    }
    // the scenes keyed for two have a file of their own (tools/skin/keyed.py data/motion/embrace_*.toml); most figures have none
    std::vector<SkinClip> scenes;
    if (ReadSkinClips(stem + "_scenes.dla", read.model, scenes, error))
    {
        read.clips.insert(read.clips.end(), std::make_move_iterator(scenes.begin()), std::make_move_iterator(scenes.end()));
    }
}

/// What the people carry and use, by the person: data/rounds.tsv, data/stands.tsv, data/opening.tsv and data/held.tsv.
struct Hands
{
    std::vector<rounds::Round> all;
    stand::Stands stands;
    beats::BeatPlaces opening;
    std::vector<held::Thing> things;

    Hands()
    {
        std::string rows;
        std::string error;
        rounds::Rounds rounds;
        talk::Talks people;
        if (!rounds.Load("data/rounds.tsv", error) || !people.Load("data/people.tsv", "data/talk.tsv", error) || !stands.Load("data/stands.tsv", people, error) || !tsv::ReadFile("data/held.tsv", rows, error) || !held::Parse(rows, things, error) || !opening.Load("data/opening.tsv", error))
        {
            DL_LOG_ERROR("Cast", "the rounds, the stands and the opening: %s; nobody carries anything", error.c_str());
            things.clear();
        }
        all = rounds.All();
    }

    /// Whether `person` has `thing` at some time: it is carried on the round, or belongs to a loop of the round, of a stand or of the opening.
    bool Has(const std::string& person, const held::Thing& thing) const
    {
        const std::string loop = thing.loops.empty() ? "" : thing.loops.front();
        const auto does = [&](const std::string& what) { return !loop.empty() && what == loop; };
        return std::any_of(all.begin(), all.end(), [&](const rounds::Round& r)
                           { return r.person == person && std::any_of(r.steps.begin(), r.steps.end(), [&](const rounds::Step& s) { return s.carries == thing.name || does(s.does); }); }) ||
               std::any_of(stands.All().begin(), stands.All().end(), [&](const stand::Stand& s) { return s.person == person && does(s.does); }) ||
               std::any_of(opening.Figures().begin(), opening.Figures().end(), [&](const beats::Figure& f) { return f.name == person && does(f.does); });
    }

    /// Adds to `out` what `person` carries and is not in it yet.
    void Of(const std::string& person, std::vector<held::Thing>& out) const
    {
        for (const held::Thing& thing : things)
        {
            if (Has(person, thing) && std::none_of(out.begin(), out.end(), [&](const held::Thing& t) { return t.name == thing.name; }))
            {
                out.push_back(thing);
            }
        }
    }
};

} // namespace

void Cast::Init(Models& models, const std::vector<cast::Member>& members)
{
    m_actors.clear();
    std::string rows;
    std::string fault;
    if (!tsv::ReadFile("data/company.tsv", rows, fault) || !cast::ParseCompany(rows, m_company, fault))
    {
        DL_LOG_ERROR("Cast", "data/company.tsv: %s; everybody is alone", fault.c_str());
    }
    m_worn.clear();
    if (!tsv::ReadFile("data/outfits.tsv", rows, fault) || !cast::ParseOutfits(rows, members, m_outfits, fault))
    {
        DL_LOG_ERROR("Cast", "data/outfits.tsv: %s; nobody changes", fault.c_str());
    }
    // the files of all of them side by side, for the people were most of the start; the GPU takes them one after another below
    std::vector<Files> files;
    const Hands hands;
    for (const cast::Member& member : members)
    {
        auto at = std::find_if(files.begin(), files.end(), [&](const Files& f) { return f.member->file == member.file; });
        if (at == files.end())
        {
            files.emplace_back().member = &member;
            at = files.end() - 1;
        }
        hands.Of(member.name, at->things);
    }
    ParallelFor(files.size(), [&files](std::size_t i) { ReadFiles(files[i]); });
    std::vector<const SkinModel*> figures;
    for (const Files& read : files)
    {
        figures.push_back(&read.model);
    }
    models.PreparePictures(figures);
    unsigned seed = 11; // the figures do not blink together
    for (const cast::Member& member : members)
    {
        const auto loaded = std::find_if(m_actors.begin(), m_actors.end(), [&](const Actor& a) { return a.file == member.file; });
        if (loaded != m_actors.end())
        {
            loaded->names.push_back(member.name);
            continue;
        }
        Files& read = *std::find_if(files.begin(), files.end(), [&](const Files& f) { return f.member->file == member.file; }); // always there
        if (!read.error.empty())
        {
            // an error when the file is there: it was cooked for another version of the game (see Gpu::LoadTraveller)
            log::Write(std::filesystem::exists(member.file) ? log::Level::Error : log::Level::Info, "Cast", "%s is a placeholder: %s",
                       member.name.c_str(), read.error.c_str());
            continue;
        }
        m_actors.emplace_back();
        Actor& actor = m_actors.back();
        actor.names = {member.name};
        actor.file = member.file;
        actor.open = member.open;
        actor.glad = member.glad;
        actor.gladness = member.gladness;
        actor.model = std::move(read.model);
        actor.skirt = std::move(read.skirt);
        actor.sleeves = std::move(read.sleeves);
        actor.clips = std::move(read.clips);
        actor.things = std::move(read.things);
        actor.hips = FindJoint(actor.model, "hips");
        if (!read.noThing.empty())
        {
            DL_LOG_ERROR("Cast", "%s carries less: %s", member.name.c_str(), read.noThing.c_str());
        }
        if (!read.noClip.empty())
        {
            DL_LOG_INFO("Cast", "%s stands without a clip: %s", member.name.c_str(), read.noClip.c_str());
        }
        const int first = models.AddSkinnedModel(actor.model, "Models.Skinned.Cast");
        if (first < 0)
        {
            read.error = "the GPU did not take the model"; // for the next one who shares the file: its model is moved away
            DL_LOG_ERROR("Cast", "%s is a placeholder: %s", member.name.c_str(), read.error.c_str());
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
            seat.look.Set(actor.model, LookSettings{.seconds = 0.3f, .chestShare = 0.15f});
            seat.gaze = CharacterGaze(actor.model);
            seat.face = CharacterFace(actor.model, seed++);
            seat.hold.Set(actor.model, Named(actor, "hold_both"), nullptr, nullptr, Named(actor, "hold_right"));
            models.SetSkinnedPose(seat.index, {0.0f, 0.0f, 0.0f}, 0.0f, 0u, {});
        }
        const auto one = std::find_if(m_outfits.begin(), m_outfits.end(), [&](const cast::Outfit& o) { return o.figure == member.name; });
        const bool changes = one != m_outfits.end() && std::any_of(m_outfits.begin(), m_outfits.end(), [&](const cast::Outfit& o) { return o.person == one->person && o.figure != one->figure; });
        actor.wearer = changes ? one->person : std::string{};
        Hold(models, actor, !changes); // until it is worn
        DL_LOG_INFO("Cast", "%s: %s, %zu vertices, %zu clips, %s", member.name.c_str(), member.file.c_str(), actor.model.vertices.size(),
                    actor.clips.size(), actor.skirt.vertexCount > 0 ? "a skirt over the legs" : "no skirt of its own");
    }
    models.PreparePictures({}); // the GPU has them
    for (const std::string& figure : cast::LostClothes(m_outfits, [this](const std::string& name) { return Has(name); }))
    {
        DL_LOG_ERROR("Cast", "%s has no model, but other clothes of the same person have: they are worn in its place (data/outfits.tsv)", figure.c_str());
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

bool Cast::Uses(const std::string& name, const std::string& does) const
{
    const auto uses = [&](const held::Thing& t) { return std::find(t.loops.begin(), t.loops.end(), does) != t.loops.end(); };
    return !does.empty() && std::any_of(m_actors.begin(), m_actors.end(), [&](const Actor& a)
                                        { return std::find(a.names.begin(), a.names.end(), name) != a.names.end() && std::any_of(a.things.begin(), a.things.end(), uses); });
}

void Cast::Clothe(cast::Placed& p, const std::string& place, const std::string& which) const
{
    const std::string figure = cast::FigureAt(m_outfits, p.name, place, which);
    p.wears = Has(figure) ? figure : std::string{};
}

std::string Cast::WornBy(const std::string& name) const
{
    const auto at = m_worn.find(name);
    return at != m_worn.end() ? at->second : name;
}

void Cast::Hold(Models& models, Actor& actor, bool worn)
{
    if (worn == actor.held)
    {
        return;
    }
    const int index = actor.seats[0].index; // the others are copies of it
    if (!worn)
    {
        models.PutAwaySkinnedModel(index, actor.model);
        actor.held = false;
        return;
    }
    const auto start = std::chrono::steady_clock::now();
    actor.held = models.TakeOutSkinnedModel(index, actor.model);
    DL_LOG_INFO("Cast", "%s is put on: %.1f ms", actor.names.front().c_str(),
                std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count());
}

void Cast::Say(const std::string& name, talk::Face face)
{
    if (Actor* actor = Find(WornBy(name)); actor != nullptr)
    {
        actor->said = face;
        actor->talks = true;
    }
}

void Cast::ClearView(Models& models, const Vec3& eye, const Vec3& her, bool follows, float dt)
{
    constexpr float kEase = 7.0f; // UNITS: 1 / seconds: gone or back in about a third of a second, on top of the soft edge of SeenShare. TUNE: 5 .. 12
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
    if (const Actor* actor = Find(p); actor != nullptr)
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

const SkinClip* Cast::Named(const Actor& actor, const std::string& name)
{
    const auto at = std::find_if(actor.clips.begin(), actor.clips.end(), [&](const SkinClip& clip) { return clip.name == name; });
    return at != actor.clips.end() ? &*at : nullptr;
}

const SkinClip* Cast::ClipFor(const Actor& actor, std::initializer_list<const char*> names)
{
    for (const char* name : names)
    {
        if (const SkinClip* const clip = Named(actor, name); clip != nullptr)
        {
            return clip;
        }
    }
    const auto idle = std::find_if(actor.clips.begin(), actor.clips.end(), [](const SkinClip& clip) { return clip.name.rfind("idle", 0) == 0; });
    return idle != actor.clips.end() ? &*idle : nullptr;
}

void Cast::SeatAll(const std::vector<cast::Placed>& people, const Vec3& seenFrom)
{
    m_here.clear();
    for (Actor& actor : m_actors)
    {
        std::vector<cast::SeatPlace> places;
        for (std::size_t i = 0; i < kWorldSeats; ++i)
        {
            actor.seats[i].taken = false;
            places.push_back({actor.seats[i].feet, actor.seats[i].posed});
        }
        std::vector<const cast::Placed*> who;
        std::vector<Vec3> feet;
        for (const cast::Placed& p : people)
        {
            if (Find(p) == &actor)
            {
                who.push_back(&p);
                feet.push_back(p.feet);
            }
        }
        const std::vector<int> seats = cast::SeatsOf(places, feet, kJump);
        for (std::size_t i = 0; i < who.size(); ++i)
        {
            if (seats[i] >= 0)
            {
                Seat& seat = actor.seats[static_cast<std::size_t>(seats[i])];
                seat.taken = true;
                const cast::Placed* const singer = cast::HeardBy(*who[i], people);
                m_here.push_back({&actor, &seat, *who[i], seenFrom, singer != nullptr ? &singer->feet : nullptr});
            }
        }
    }
    for (Here& h : m_here) // now that nobody moves in the list any more
    {
        if (const cast::Company* const row = h.p.scene.empty() ? cast::CompanyOf(m_company, h.p) : nullptr; row != nullptr)
        {
            const std::string& name = row->one == h.p.name ? row->other : row->one;
            const auto other = std::find_if(m_here.begin(), m_here.end(), [&](const Here& o) { return o.p.name == name && (o.p.states & h.p.states) != 0; });
            h.other = other != m_here.end() ? &*other : nullptr;
            h.rest = row->rest;
        }
    }
}

void Cast::Tell(const Here& h, CastPlay::Begun begun)
{
    if (begun == CastPlay::Begun::Ask)
    {
        h.other->seat->play.Owe("_answer", kAnswers);
    }
    if (begun == CastPlay::Begun::LetGo && h.other != nullptr)
    {
        h.other->seat->play.LetOff();
    }
    if (begun == CastPlay::Begun::Listen)
    {
        for (const Here& o : m_here)
        {
            if (o.seat != h.seat && o.singer == h.singer && cast::Claps(o.p) && o.seat->play.Free())
            {
                o.seat->play.Owe("listen_1", kJoinsFirst + (kJoinsLast - kJoinsFirst) * cast::PhaseOf(o.p.name));
            }
        }
    }
}

void Cast::Place(Models& models, const std::vector<cast::Placed>& people, const Vec3& seenFrom, const Vec3& camera, unsigned now, float dt)
{
    const auto start = std::chrono::steady_clock::now();
    SeatAll(people, seenFrom);
    for (const Here& h : m_here) // first what comes, then what goes: what the two have in common stays
    {
        Hold(models, *h.actor, true);
    }
    for (Actor& actor : m_actors)
    {
        const bool worn = actor.wearer.empty() || std::any_of(m_here.begin(), m_here.end(), [&](const Here& h) { return h.actor == &actor; });
        const bool other = !worn && std::any_of(m_actors.begin(), m_actors.end(), [&](const Actor& a) { return &a != &actor && a.held && a.wearer == actor.wearer; });
        actor.sincePhoto = std::min(actor.sincePhoto + 1, cast::kPhotoKeeps + 1);
        Hold(models, actor, actor.held && !cast::ClothesLeave(worn, other, actor.sincePhoto)); // when she is nowhere, one stays as it is
    }
    for (const Here& h : m_here)
    {
        if (!h.actor->wearer.empty() && (h.p.states & now) != 0)
        {
            m_worn[h.p.name] = h.actor->names.front();
        }
        Seat& seat = *h.seat;
        const cast::Placed& p = h.p;
        // the people of a scene are what the camera is there for, wherever Nagi is meanwhile
        const bool shown = (p.states & now) != 0;
        const bool close = !p.scene.empty() || cast::Lives(p.feet, seenFrom, camera);
        if ((shown && (close || p.left >= 0.0f)) || !seat.posed || Apart(seat.feet, p.feet) > kJump)
        {
            Tell(h, Pose(models, h, close ? Detail::Whole : Detail::Body, dt));
            ++m_posed;
        }
        else // far off or in another moment: the pose is kept, the place goes on (Sora walks away at noon)
        {
            seat.root = {p.feet.x + seat.root.x - seat.feet.x, p.feet.y + seat.root.y - seat.feet.y, p.feet.z + seat.root.z - seat.feet.z};
            seat.feet = p.feet;
            seat.yaw = p.yaw;
        }
        models.SetSkinnedPose(seat.index, {seat.root.x, seat.root.y, seat.root.z}, seat.yaw, p.states, seat.skin);
        models.SetSkinnedRide(seat.index, p.rides, p.boatX, p.boatZ);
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

bool Cast::PlaceInPhoto(Models& models, const std::vector<cast::Placed>& people, const Vec3& seenFrom, bool goesOn)
{
    bool still = true;
    for (Actor& actor : m_actors)
    {
        Seat& seat = actor.seats[kPhotoSeat];
        const auto p = std::find_if(people.begin(), people.end(), [&](const cast::Placed& one) { return Find(one) == &actor; });
        if (p != people.end())
        {
            Hold(models, actor, true); // Place puts away what is not worn there, once the photos are drawn
            actor.sincePhoto = 0;
            if (!goesOn)
            {
                seat.posed = false; // still, as a photo is: nothing swings on from the photo before
                Pose(models, {&actor, &seat, *p, seenFrom}, Detail::Whole, 0.0f);
            }
            else if (actor.sleeves.vertexCount > 0 && !seat.sleeves.Settled())
            {
                HangSleeves(models, actor, seat, PlacedAt(seat.root, seat.yaw), p->air, 0.0f);
            }
            still = still && (actor.sleeves.vertexCount == 0 || seat.sleeves.Settled());
        }
        models.SetSkinnedPose(seat.index, {seat.root.x, seat.root.y, seat.root.z}, seat.yaw, p != people.end() ? p->states : 0u, seat.skin);
    }
    return still;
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

float Cast::Arrive(const Here& h, float dt)
{
    Seat& seat = *h.seat;
    const cast::Placed& p = h.p;
    const float moved = std::hypot(p.feet.x - seat.feet.x, p.feet.z - seat.feet.z);
    const bool fresh = !seat.posed || Apart(seat.feet, p.feet) > kJump || seat.scene != p.scene;
    if (fresh)
    {
        seat.springs.Reset();
        seat.skirt.Reset();
        seat.sleeves.Reset();
        seat.spread = &seat == &h.actor->seats[kPhotoSeat]; // in the world somebody new may stand close before the camera
        seat.play.Start(p.name, h.actor->model.joints.size());
        seat.speed = 0.0f;
        seat.treads = 0.0f;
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
    seat.play.Loop(seat.speed > kWalks ? ClipFor(*h.actor, {"walk"}) : ClipFor(*h.actor, {p.does.c_str(), cast::ClipOf(p.idle, h.actor->talks), still, "stand"}), !p.does.empty() && p.does != "stand");
    return fresh ? 0.0f : moved;
}

Holds Cast::HoldsOf(const Here& h)
{
    const std::vector<held::Thing>& things = h.actor->things;
    const auto thing = std::find_if(things.begin(), things.end(), [&](const held::Thing& t) { return t.name == h.p.carries; });
    const SkinClip* const loop = h.seat->play.Now();
    const bool free = loop != nullptr && (loop->loopMetres > 0.0f || loop->name == "stand" || loop->name == "talk"); // a loop of work has hands of its own
    // taking up and laying down begin and end in the arms of the way
    const bool same = h.seat->play.In("lift", 0.77f, 1.0f) || h.seat->play.In("lay", 0.0f, 0.06f);
    if (thing == things.end() || !(free || same))
    {
        return Holds::None;
    }
    return thing->arms == held::Arms::Both ? Holds::Keg : Holds::Lamp;
}

Cast::Look Cast::LookOf(const Here& h)
{
    const cast::Placed& p = h.p;
    const auto to = [&](const Vec3& feet, float most)
    {
        const Vec3 eyes{feet.x, feet.y + kEyes, feet.z};
        return Look{eyes, std::clamp(TurnTo(p.feet, p.yaw, eyes), -most, most), true};
    };
    if (h.seat->play.Greets())
    {
        return to(h.nagi, kToOther);
    }
    if (h.seat->play.WithCompany() && h.other != nullptr)
    {
        return to(h.other->p.feet, kToOther);
    }
    if (h.singer != nullptr && !cast::Attends(p, h.nagi))
    {
        return to(*h.singer, 3.1415927f);
    }
    return {h.nagi, p.headTurn, p.looks && !h.seat->play.Acts()}; // an act has a look of its own
}

void Cast::Dress(Models& models, const Here& h, const Affine& placed, float dt)
{
    const Actor& actor = *h.actor;
    Seat& seat = *h.seat;
    const cast::Placed& p = h.p;
    if (actor.skirt.vertexCount > 0)
    {
        if (actor.sleeves.vertexCount > 0) // the clothes that are made for the wind
        {
            seat.skirt.wind[0] = p.air.x, seat.skirt.wind[1] = p.air.y, seat.skirt.wind[2] = p.air.z;
        }
        seat.skirt.Update(actor.skirt, actor.model, seat.skin, placed, dt, models.SkirtLook());
    }
    if (actor.sleeves.vertexCount > 0)
    {
        seat.sleeves.MakeRoom(actor.sleeves, actor.model, seat.skin, seat.skirt.Cage(), actor.skirt.columns);
        HangSleeves(models, actor, seat, placed, p.air, dt); // until they hang she is drawn as she was from far off
    }
    else if (actor.skirt.vertexCount > 0)
    {
        models.SetSkinnedCloth(seat.index, actor.skirt.firstVertex, actor.skirt.vertexCount, seat.skirt.Drawn());
    }
    const talk::Expression said = talk::ExpressionOf(p.startled ? talk::Face::Surprise : actor.said, actor.open);
    if (actor.said == talk::Face::Neutral && !p.startled && p.glad && !actor.glad.empty())
    {
        seat.face.SetFace(actor.glad, actor.gladness);
    }
    else if (actor.said == talk::Face::Neutral && !p.startled && p.calm)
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

bool Cast::HangSleeves(Models& models, const Actor& actor, Seat& seat, const Affine& placed, const Vec3& air, float dt)
{
    const float wind[3] = {air.x, air.y, air.z};
    seat.sleeves.Update(actor.sleeves, actor.model, seat.skin, placed, wind, dt, seat.spread);
    if (!seat.sleeves.Settled())
    {
        return false;
    }
    seat.sleeves.LayHair(actor.sleeves, actor.model, seat.skin, dt);
    const std::uint32_t first = JoinCloth(actor.skirt, seat.skirt, actor.sleeves, seat.sleeves, seat.cloth);
    models.SetSkinnedCloth(seat.index, first, static_cast<std::uint32_t>(seat.cloth.size() / 8), seat.cloth);
    return true;
}

void Cast::ShowHands(const Actor& actor, Seat& seat, const cast::Placed& p, const Affine& placed)
{
    std::vector<std::string> seen{p.lies.empty() ? p.carries : p.lies};
    for (const held::Thing& thing : actor.things)
    {
        held::Carry(actor.model, thing, seat.skin);
        if (thing.name == p.lies)
        {
            held::Lay(actor.model, thing, PlacedAt(p.lain, p.lainYaw), placed, p.laid, seat.skin);
        }
        if (std::any_of(thing.loops.begin(), thing.loops.end(), [&](const std::string& loop) { return seat.play.In(loop, thing.from, thing.to); }))
        {
            seen.push_back(thing.name);
        }
    }
    held::Show(actor.model, seen, seat.skin);
}

CastPlay::Begun Cast::Pose(Models& models, const Here& h, Detail detail, float dt)
{
    Actor& actor = *h.actor;
    Seat& seat = *h.seat;
    const cast::Placed& p = h.p;
    const float moved = Arrive(h, dt);
    CastPlay::Begun begun = CastPlay::Begun::Nothing;
    std::vector<Affine> turns;
    ClipPose pose;
    const bool inScene = PoseScene(actor, seat, p, pose);
    if (inScene && seat.sceneSeconds == 0.0f)
    {
        // read by tools/playthrough.py: without the file of its clips the figure only stands there, and nothing else says so
        DL_LOG_INFO("Cast", "%s plays the scene %s", p.name.c_str(), p.scene.c_str());
    }
    if (!inScene)
    {
        const bool busy = cast::Attends(p, h.nagi) || actor.talks;
        const bool company = h.other != nullptr && cast::Chats(p) && h.other->seat->play.CanAnswer(h.other->actor->clips) && !cast::Attends(h.other->p, h.nagi) && !h.other->actor->talks;
        constexpr float kSees = 1.4f; // UNITS: radians to either side: she is before them. TUNE: 1 .. 1.6
        const bool faces = p.greets && p.looks && std::fabs(h.nagi.y - p.feet.y) < stand::kTurnsNone && std::fabs(TurnTo(p.feet, p.yaw, h.nagi)) < kSees;
        const float toHer = std::hypot(h.nagi.x - p.feet.x, h.nagi.z - p.feet.z);
        begun = seat.play.MoveOn(actor.clips, {busy, h.singer != nullptr && cast::Claps(p), company, h.rest, p.left, toHer, faces && !actor.talks}, moved, dt);
    }
    const Look look = LookOf(h);
    const bool looks = look.on && !inScene; // a keyed scene turns the heads itself
    const float follows = seat.sceneSeconds == 0.0f ? kAtOnce : dt;
    const float away = std::hypot(look.at.x - p.feet.x, look.at.z - p.feet.z);
    const float reach = p.reads ? 0.5f * away : away; // the photo is held out half way between the two
    const float high = p.reads ? p.feet.y + kPhotoHigh : look.at.y;
    if (inScene)
    {
        turns = PoseTurns(actor.model, pose, actor.hips);
    }
    else if (seat.play.Now() != nullptr)
    {
        pose = seat.play.Pose();
        seat.hold.Apply(pose, HoldsOf(h), {}, follows);
        const float target[3] = {reach * std::sin(look.turn), high - p.feet.y, reach * std::cos(look.turn)}; // model space
        seat.look.Update(looks ? target : nullptr, pose.rise, follows);
        seat.look.Apply(actor.model, pose);
        turns = PoseTurns(actor.model, pose, actor.hips);
    }
    else
    {
        turns = RelaxedPose(actor.model, kArmDown, kElbowBend);
    }
    const bool onWay = p.left >= 0.0f && !inScene; // the places have loops of their own, keyed with still feet
    if (onWay && seat.treads == 0.0f)
    {
        seat.tread.Set(actor.model, FootIkSettings{});
    }
    seat.treads += ((onWay ? 1.0f : 0.0f) - seat.treads) * (1.0f - std::exp(-dt / kTreads));
    seat.treads = !onWay && seat.treads < 0.01f ? 0.0f : seat.treads;
    if (seat.treads > 0.0f && seat.tread.Ready())
    {
        const float feet[3] = {seat.root.x, seat.root.y, seat.root.z};
        seat.tread.Apply(actor.model, turns, pose.rise, 0.0f, seat.treads, seat.speed, feet, p.yaw, {}, dt); // the ways are level: no floor asked
    }
    const Affine placed = PlacedAt(seat.root, p.yaw);
    const float way = p.yaw + look.turn;
    const float eyes[3] = {p.feet.x + reach * std::sin(way), high, p.feet.z + reach * std::cos(way)};
    seat.gaze.Apply(actor.model, turns, placed, looks ? eyes : nullptr);
    seat.gaze.Ease(turns, follows, kEyesFollow);
    if (detail == Detail::Whole && seat.detail == Detail::Body)
    {
        seat.springs.Reset(); // they were left where the figure passed out of sight
        seat.skirt.Reset();
        seat.sleeves.Reset();
        seat.spread = seat.spread || seat.sceneSeconds > 0.0f; // they have stood there: it is Nagi who comes near
    }
    seat.detail = detail;
    if (detail == Detail::Whole)
    {
        seat.springs.wind[0] = p.air.x, seat.springs.wind[1] = p.air.y, seat.springs.wind[2] = p.air.z;
        seat.springs.Update(actor.model, turns, placed, dt);
    }
    seat.skin = SkinMatrices(actor.model, turns);
    if (detail == Detail::Whole)
    {
        Dress(models, h, placed, dt);
    }
    ShowHands(actor, seat, p, placed); // after the dress: what is carried goes with the arms that made room for it
    return begun;
}

} // namespace dl
