// test_cast.cpp - the list of the people's models (src/scene/CastList.h, data/cast.tsv).
// Checks:
//   1. a row is a name, a .dls file, and quiet or open; a fault names its line and leaves the list empty
//   2. the clip of each idle, and how tall a placeholder is
//   3. the small acts: when and which, never one twice running, the same in every run, and no two people alike
//      data/company.tsv: who stands with whom, which seat each keeps, and who has Nagi so near that they are hers
//   4. who listens: before Suzu, near, in the same moment
//   5. from one clip to the next (src/app/ClipChange.h), and set down somewhere else within a change
//   6. data/cast.tsv: every name is a person, a figure of the scenes or the clothes of one, so no model is cooked for nobody
//   7. data/outfits.tsv: a fault names its line; every place where such a person is has one row, and no row is for nowhere;
//      Suzu wears her stage dress everywhere but at noon
// Build and run (from the repository root):
#include "app/ClipChange.h"
#include "scene/CastList.h"

#include <cmath>
#include <cstdio>
#include <iterator>
#include <set>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

namespace
{

int g_checks = 0;
int g_failed = 0;

#define CHECK(x)                                                                                                       \
    do                                                                                                                 \
    {                                                                                                                  \
        ++g_checks;                                                                                                    \
        if (!(x))                                                                                                      \
        {                                                                                                              \
            ++g_failed;                                                                                                \
            std::printf("FAIL line %d: %s\n", __LINE__, #x);                                                           \
        }                                                                                                              \
    } while (false)

void TestParse()
{
    std::vector<dl::cast::Member> list;
    std::string error;
    CHECK(dl::cast::Parse("# people\nsora\tbuild/skin/sora.dls\topen\nsuzu\tb.dls\tquiet\n", list, error));
    CHECK(list.size() == 2 && list[0].name == "sora" && list[1].file == "b.dls" && list[0].open && !list[1].open);
    for (const char* wrong : {"sora\n", "sora\ta.dls\n", "sora\tsora.vrm\topen\n", "\tb.dls\topen\n", "sora\ta.dls\topen\nsora\tb.dls\topen\n", "sora\ta.dls\tx\n", "a\ta.dls\tquiet\thappy\n", "a\ta.dls\tquiet\thappy\t2\n"})
    {
        error.clear();
        CHECK(!dl::cast::Parse(wrong, list, error) && list.empty() && !error.empty());
    }
}

void TestStage()
{
    // who watches is glad and who listens is calm; who only stands is neither, nor is Suzu herself
    const dl::Vec3 singer{10.0f, 1.6f, -23.0f};
    dl::cast::Placed p{"crowd_a", {11.0f, 1.0f, -26.0f}, 0.0f, 0.0f, true, 1u, dl::stand::Idle::Watch};
    dl::cast::WatchStage(p, singer);
    CHECK(p.glad && !p.calm);
    CHECK(!dl::cast::Chats(p));
    p.idle = dl::stand::Idle::Listen;
    dl::cast::WatchStage(p, singer);
    CHECK(p.calm && !p.glad);
    CHECK(!dl::cast::Chats(p));
    p.idle = dl::stand::Idle::Stand;
    dl::cast::WatchStage(p, singer);
    CHECK(!p.glad && !p.calm);
    CHECK(dl::cast::Chats(p));
    dl::cast::Placed suzu{"suzu", singer, 0.0f, 0.0f, true, 1u, dl::stand::Idle::Watch};
    dl::cast::WatchStage(suzu, singer);
    CHECK(!suzu.glad);
    CHECK(dl::cast::CalmOf("gou") >= 0.25f && dl::cast::CalmOf("gou") <= 0.5f);
}

void TestShown()
{
    using dl::stand::Idle;
    CHECK(std::string(dl::cast::ClipOf(Idle::Stand, false)) == "stand" && std::string(dl::cast::ClipOf(Idle::Sit, false)) == "sit");
    CHECK(std::string(dl::cast::ClipOf(Idle::Stand, true)) == "talk" && std::string(dl::cast::ClipOf(Idle::Sit, true)) == "sit_talk");
    CHECK(std::string(dl::cast::ClipOf(Idle::Watch, false)) == "stand" && std::string(dl::cast::ClipOf(Idle::Listen, false)) == "stand");
    CHECK(std::string(dl::cast::ClipOf(Idle::Talk, false)) == "talk" && std::string(dl::cast::ClipOf(Idle::Crouch, true)) == "crouch");
    const float teru = dl::cast::PhaseOf("teru");
    CHECK(teru >= 0.0f && teru < 1.0f && teru == dl::cast::PhaseOf("teru") && teru != dl::cast::PhaseOf("suzu"));
    const dl::cast::Placed sora{"sora", {}, 0.0f, 0.0f, false, 1u, Idle::Stand};
    const dl::cast::Placed kochi{"kochi", {}, 0.0f, 0.0f, false, 1u, Idle::Sit};
    const dl::cast::Placed suzu{"suzu", {}, 0.0f, 0.0f, false, 1u, Idle::Stand};
    CHECK(dl::cast::PlaceholderHeight(kochi) < dl::cast::PlaceholderHeight(sora));
    CHECK(dl::cast::PlaceholderHeight(sora) < dl::cast::PlaceholderHeight(suzu));
}

void TestActs()
{
    const dl::cast::Rest rest{2.0f, 4.0f};
    std::set<int> firsts;
    const char* const people[] = {"suzu", "teru", "kochi", "gou", "captain", "shelter", "crowd_a", "crowd_b", "crowd_c", "crowd_d"};
    for (const char* name : people)
    {
        dl::cast::ActClock clock(name);
        dl::cast::ActClock again(name);
        int waited = 0;
        int last = 0;
        for (int act = 0; act < 40; ++act)
        {
            int frames = 1;
            while (!clock.Due(0.01f, rest))
            {
                CHECK(!again.Due(0.01f, rest));
                ++frames;
            }
            CHECK(again.Due(0.01f, rest)); // a played run repeats
            CHECK(frames <= 402 && (act == 0 || frames >= 199)); // the first comes sooner
            const int next = clock.Next(3);
            CHECK(next == again.Next(3) && next >= 1 && next <= 3 && next != last);
            last = next;
            waited = act == 0 ? frames : waited;
        }
        firsts.insert(waited);
        CHECK(clock.Next(1) == 1 && clock.Next(1) == 1);
    }
    CHECK(firsts.size() > std::size(people) - 2); // hardly two begin together
}

/// data/company.tsv: a wrong row is refused, a person has one row in a moment, and the two of a row do stand together.
void TestCompany()
{
    std::vector<dl::cast::Company> rows;
    std::string error;
    CHECK(dl::cast::ParseCompany("noon\tcrowd_c\tcrowd_a\t1.5 3\nopening\tcrowd_a\t\t4 7\n", rows, error) && rows.size() == 2);
    for (const char* wrong : {"dawn\ta\tb\t1 2\n", "noon\ta\ta\t1 2\n", "noon\ta\tb\t2 1\n", "noon\ta\tb\t1\n", "noon\ta\tb\n", "noon\ta\tb\t1 2\nnoon\tb\t\t1 2\n"})
    {
        CHECK(!dl::cast::ParseCompany(wrong, rows, error) && rows.empty() && !error.empty());
    }
    std::string company;
    CHECK(dl::tsv::ReadFile("data/company.tsv", company, error) && dl::cast::ParseCompany(company, rows, error));
    std::string stands;
    std::string opening;
    CHECK(dl::tsv::ReadFile("data/stands.tsv", stands, error) && dl::tsv::ReadFile("data/opening.tsv", opening, error));
    const auto places = [&](const std::string& moment, const std::string& name)
    {
        std::vector<std::pair<std::string, dl::Vec3>> out; // the flag of the row, which two who stand together share, and the place
        dl::tsv::EachRow(moment == "opening" ? opening : stands, [&](const std::vector<std::string>& cells, int)
        {
            const bool figure = moment == "opening" && cells[0] == "figure" && cells[1] == name;
            if (figure || (moment != "opening" && cells[0] == name && cells[1] == moment))
            {
                dl::Vec3 at{};
                std::istringstream(cells[2]) >> at.x >> at.y >> at.z;
                out.push_back({figure ? "" : cells[5], at});
            }
            return true;
        });
        return out;
    };
    dl::tsv::EachRow(company, [&](const std::vector<std::string>& cells, int)
    {
        const auto one = places(cells[0], cells[1]);
        CHECK(!one.empty());
        int together = cells[2].empty() ? 1 : 0;
        for (const auto& a : one)
        {
            for (const auto& b : places(cells[0], cells[2]))
            {
                together += a.first == b.first && std::hypot(a.second.x - b.second.x, a.second.z - b.second.z) < 3.0f ? 1 : 0;
            }
        }
        CHECK(together > 0);
        return true;
    });
    const dl::cast::Placed seller{"crowd_c", {}, 0.0f, 0.0f, true, 1u << dl::scene::SceneryOf(dl::day::Moment::Noon).state};
    const dl::cast::Placed later{"crowd_c", {}, 0.0f, 0.0f, true, 1u << dl::scene::SceneryOf(dl::day::Moment::Night).state};
    CHECK(dl::cast::CompanyOf(rows, seller) != nullptr && dl::cast::CompanyOf(rows, seller)->other == "crowd_a");
    CHECK(dl::cast::CompanyOf(rows, later) == nullptr);
}

/// The seats of one model: who was there keeps the seat, whoever comes first in the list.
void TestSeats()
{
    using dl::cast::SeatsOf;
    const std::vector<dl::cast::SeatPlace> seats = {{{10.0f, 1.0f, 0.0f}, true}, {{0.0f, 0.0f, 0.0f}, false}, {{30.0f, 1.0f, 0.0f}, true}};
    const dl::Vec3 shown{10.1f, 1.0f, 0.0f}; // a step on from the first seat
    const dl::Vec3 fresh{12.0f, 1.0f, 0.0f}; // of the other moment of a ripple: the first seat is the nearest one to it as well
    CHECK(SeatsOf(seats, {fresh, shown}, 0.6f) == std::vector<int>({1, 0}));
    CHECK(SeatsOf(seats, {shown, fresh}, 0.6f) == std::vector<int>({0, 1}));
    CHECK(SeatsOf(seats, {{0.1f, 0.0f, 0.0f}}, 0.6f) == std::vector<int>({1})); // never shown: free, and nobody's
    CHECK(SeatsOf(seats, {fresh, shown, fresh, fresh}, 0.6f) == std::vector<int>({1, 0, 2, -1}));
}

/// Who has Nagi near is hers, by the way over the ground, from where the head is half turned to her on.
void TestAttends()
{
    const dl::cast::Placed p{"teru", {1.0f, 8.3f, 2.0f}};
    CHECK(dl::cast::Attends(p, {1.0f, 9.8f, 5.4f}) && !dl::cast::Attends(p, {1.0f, 9.8f, 5.6f}));
    CHECK(!dl::cast::Attends(p, {1.0f, 15.0f, 2.0f})); // on the floor above
    dl::cast::Placed other = p;
    other.idle = dl::stand::Idle::Watch;
    CHECK(dl::cast::Attends(other, {1.0f, 9.8f, 2.5f}));
    other.idle = dl::stand::Idle::Listen; // the singer keeps their eyes, also with her beside them
    CHECK(!dl::cast::Attends(other, {1.0f, 9.8f, 2.5f}));
    const float half = dl::stand::HeadTurn(p.feet, 0.0f, {4.5f, 8.3f, 2.0f});
    const float whole = dl::stand::HeadTurn(p.feet, 0.0f, {2.0f, 8.3f, 2.0f});
    CHECK(std::fabs(half - 0.5f * whole) < 1.0e-3f);
}

void TestListeners()
{
    using dl::stand::Idle;
    const dl::cast::Placed suzu{"suzu", {10.0f, 1.6f, -23.15f}, 3.5f, 0.0f, true, 1u, Idle::Stand};
    dl::cast::Placed one{"crowd_a", {11.0f, 1.0f, -25.1f}, -0.17f, 0.0f, true, 1u, Idle::Stand};
    std::vector<dl::cast::Placed> people = {one, suzu};
    CHECK(dl::cast::HeardBy(one, people) == &people[1] && dl::cast::HeardBy(people[1], people) == nullptr);
    for (const Idle idle : {Idle::Stand, Idle::Watch, Idle::Listen, Idle::Talk, Idle::Sit, Idle::Crouch})
    {
        one.idle = idle;
        CHECK((dl::cast::HeardBy(one, people) != nullptr) == (idle != Idle::Talk && idle != Idle::Crouch));
    }
    one.idle = Idle::Stand;
    CHECK(dl::cast::Claps(one));
    one.does = "hear"; // a loop of their own: they hear her still and do not clap, which would end in the standing loop
    CHECK(!dl::cast::Claps(one) && dl::cast::HeardBy(one, people) == &people[1]);
    one.does = "stand";
    CHECK(dl::cast::Claps(one));
    one.does = "";
    one.startled = true; // the wave has them: no song, no smile
    dl::cast::Placed watching = one;
    watching.idle = Idle::Watch;
    dl::cast::WatchStage(watching, people[1].feet);
    CHECK(dl::cast::HeardBy(one, people) == nullptr && !watching.glad && !watching.calm);
    one.startled = false;
    // who lives: near Nagi, or near the camera of a picture while she is far away
    CHECK(dl::cast::Lives({}, {24.0f, 0.0f, 0.0f}, {90.0f, 0.0f, 0.0f}) && dl::cast::Lives({}, {90.0f, 0.0f, 0.0f}, {0.0f, 3.0f, 24.0f}));
    CHECK(!dl::cast::Lives({}, {90.0f, 0.0f, 0.0f}, {0.0f, 0.0f, 25.1f}));
    one.states = 2u; // in another moment
    CHECK(dl::cast::HeardBy(one, people) == nullptr);
    one.states = 1u;
    one.yaw = 3.0f; // the back to her
    CHECK(dl::cast::HeardBy(one, people) == nullptr);
    one.yaw = -0.17f;
    one.feet.z = -33.0f; // too far off
    CHECK(dl::cast::HeardBy(one, people) == nullptr);
}

/// From clip to clip: the first has nothing before it, the next is blended from what is on.
void TestChanges()
{
    struct Playing
    {
        const char* loop = nullptr;
    };
    dl::ClipChange<Playing> plays;
    plays.Start({"stand"});
    CHECK(!plays.Mixes()); // nothing before it: no change to be seen
    plays.Start({"talk"});
    CHECK(plays.Mixes() && plays.before.loop != nullptr && plays.Share() == 0.0f);
    CHECK(std::fabs(plays.MoveOn(0.15f, 0.3f) - 0.5f) < 1.0e-5f);
}

void TestData()
{
    std::string text;
    std::string error;
    std::set<std::string> known;
    std::vector<dl::cast::Member> list;
    CHECK(dl::tsv::ReadFile("data/cast.tsv", text, error) && dl::cast::Parse(text, list, error));
    CHECK(!list.empty());
    std::vector<dl::cast::Outfit> outfits;
    CHECK(dl::tsv::ReadFile("data/outfits.tsv", text, error) && dl::cast::ParseOutfits(text, list, outfits, error));
    for (const char* file : {"data/people.tsv", "data/opening.tsv", "data/ending.tsv"})
    {
        CHECK(dl::tsv::ReadFile(file, text, error));
        dl::tsv::EachRow(text, [&](const std::vector<std::string>& cells, int)
        {
            known.insert(cells[0] == "figure" && cells.size() > 1 ? cells[1] : cells[0]);
            return true;
        });
    }
    std::set<std::string> dressed;
    for (const dl::cast::Outfit& o : outfits)
    {
        CHECK(known.count(o.person) == 1);
        dressed.insert(o.person);
        known.insert(o.figure);
    }
    for (const dl::cast::Member& m : list)
    {
        CHECK(known.count(m.name) == 1);
    }
    std::set<std::vector<std::string>> places; // person, place, which: where the people with other clothes are
    for (const std::string file : {"stands", "opening", "ending"})
    {
        CHECK(dl::tsv::ReadFile(("data/" + file + ".tsv").c_str(), text, error));
        dl::tsv::EachRow(text, [&](const std::vector<std::string>& cells, int)
        {
            const bool stand = file == "stands" && cells.size() == 6 && !cells[2].empty() && dressed.count(cells[0]) == 1;
            const bool figure = file != "stands" && cells[0] == "figure" && dressed.count(cells[1]) == 1;
            if (stand || figure)
            {
                places.insert(stand ? std::vector<std::string>{cells[0], cells[1], cells[5]} : std::vector<std::string>{cells[1], file, cells.back().substr(0, cells.back().find(':'))}); // GROUP:what they do
            }
            return true;
        });
    }
    CHECK(places.size() == outfits.size());
    for (const dl::cast::Outfit& o : outfits)
    {
        CHECK(places.count({o.person, o.place, o.which}) == 1);
    }
    std::size_t staged = 0;
    for (const std::vector<std::string>& at : places) // the rule of Suzu's clothes (DESIGN 6.7), over the places as they are and not over the table
    {
        if (at[0] == "suzu")
        {
            CHECK(dl::cast::FigureAt(outfits, at[0], at[1], at[2]) == (at[1] == "noon" ? "suzu" : "suzu_stage"));
            staged += at[1] == "noon" ? 0 : 1;
        }
    }
    CHECK(staged >= 7);
    CHECK(dl::cast::FigureAt(outfits, "suzu", "noon", "") == "suzu" && dl::cast::FigureAt(outfits, "teru", "noon", "") == "teru");
    // one set of clothes without its model is a fault and is named once; nobody cooked at all, as in a fresh clone, is none
    using Names = std::vector<std::string>;
    CHECK(dl::cast::LostClothes(outfits, [](const std::string& name) { return name != "suzu_stage"; }) == Names{"suzu_stage"});
    CHECK(dl::cast::LostClothes(outfits, [](const std::string& name) { return name != "suzu"; }) == Names{"suzu"});
    CHECK(dl::cast::LostClothes(outfits, [](const std::string&) { return true; }).empty());
    CHECK(dl::cast::LostClothes(outfits, [](const std::string& name) { return name == "teru"; }).empty());
    // six photos in a row show the other clothes: they come once and leave once, when the photos are long drawn
    int since = dl::cast::kPhotoKeeps + 1;
    bool held = false;
    int came = 0;
    int left = 0;
    for (int frame = 0; frame < 200; ++frame)
    {
        if (held && dl::cast::ClothesLeave(false, true, since = std::min(since + 1, dl::cast::kPhotoKeeps + 1)))
        {
            held = false;
            ++left;
        }
        if (frame < 12 && frame % 2 == 0)
        {
            came += held ? 0 : 1;
            held = true;
            since = 0;
        }
    }
    CHECK(came == 1 && left == 1 && !held);
    CHECK(!dl::cast::ClothesLeave(true, true, 1000) && !dl::cast::ClothesLeave(false, false, 1000)); // worn, or the only ones there
    for (const char* wrong : {"suzu\tnoon\t\n", "suzu\tdawn\t\tsuzu\n", "suzu\tnoon\t\tnobody\n", "suzu\tnoon\t\tsuzu\nsuzu\tnoon\t\tsuzu\n"})
    {
        error.clear();
        CHECK(!dl::cast::ParseOutfits(wrong, list, outfits, error) && outfits.empty() && !error.empty());
    }
}

} // namespace

int main()
{
    // who is drawn in part: one on the line from the camera to her, or in the camera; not one beside it, behind it, or beside her
    const dl::Vec3 eye{0.0f, 2.0f, 0.0f};
    const dl::Vec3 her{0.0f, 1.5f, 3.0f};
    const auto ghost = [](float share) { return std::fabs(share - dl::cast::kGhost) < 1.0e-4f; };
    CHECK(ghost(dl::cast::SeenShare(eye, her, {0.2f, 0.0f, 1.5f})) && ghost(dl::cast::SeenShare(eye, her, {0.0f, 0.5f, 0.1f})));
    // past somebody at a run nothing jumps: 6 cm aside, a frame of a sprint, change the share by little
    for (float aside = 0.0f; aside < 1.2f; aside += 0.06f)
    {
        CHECK(std::fabs(dl::cast::SeenShare(eye, her, {aside, 0.0f, 1.9f}) - dl::cast::SeenShare(eye, her, {aside + 0.06f, 0.0f, 1.9f})) < 0.2f);
    }
    CHECK(dl::cast::SeenShare(eye, her, {0.9f, 0.0f, 1.9f}) == 1.0f && dl::cast::SeenShare(eye, her, {0.0f, 0.5f, -1.0f}) == 1.0f);
    CHECK(dl::cast::SeenShare(eye, her, {0.0f, 0.0f, 2.8f}) == 1.0f && dl::cast::SeenShare(eye, her, {0.0f, -4.0f, 1.5f}) == 1.0f); // the last on the floor below
    CHECK(dl::cast::SeenShare(her, her, {0.0f, 0.0f, 3.0f}) == 1.0f);
    CHECK(ghost(dl::cast::SeenShare(eye, her, {0.7f, 0.3f, 0.7f})) && dl::cast::SeenShare(eye, her, {1.5f, 0.3f, 1.5f}) == 1.0f); // beside the line, close before the camera
    // a scene for two: the move once, then the loop round and round
    CHECK(dl::cast::SceneTime(0.0f, 3.6f, 6.0f).in && dl::cast::SceneTime(3.5f, 3.6f, 6.0f).in);
    CHECK(!dl::cast::SceneTime(3.6f, 3.6f, 6.0f).in && dl::cast::SceneTime(3.6f, 3.6f, 6.0f).seconds == 0.0f);
    CHECK(std::fabs(dl::cast::SceneTime(10.6f, 3.6f, 6.0f).seconds - 1.0f) < 1.0e-4f);
    CHECK(!dl::cast::SceneTime(0.0f, 0.0f, 6.0f).in); // without a move the loop begins at once
    TestParse();
    TestShown();
    TestStage();
    TestActs();
    TestCompany();
    TestSeats();
    TestAttends();
    TestListeners();
    TestChanges();
    TestData();
    std::printf("cast: %d checks passed, %d failed\n", g_checks - g_failed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
