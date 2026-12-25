// test_cast.cpp - the list of the people's models (src/scene/CastList.h, data/cast.tsv).
// Checks:
//   1. a row is a name, a .dls file, and quiet or open; a fault names its line and leaves the list empty
//   2. the clip of each idle, and how tall a placeholder is
//   3. the small acts: after one round of the loop or two, never one twice running, the same in every run, and no two people alike
//   4. who listens: before Suzu, near, in the same moment
//   5. from one clip to the next (src/app/ClipChange.h), back again, and set down somewhere else within a change
//   6. data/cast.tsv: every name is a person or a figure of the scenes, so no model is cooked for nobody
// Build and run (from the repository root):
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_cast.cpp -o test_cast
#include "app/ClipChange.h"
#include "scene/CastList.h"

#include <cmath>
#include <cstdio>
#include <iterator>
#include <set>
#include <string>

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
    // before the stage and facing it: glad, the eyes on the singer; Nagi beside them has their eyes; who only stands is not glad; a turned back
    const dl::Vec3 singer{10.0f, 1.6f, -23.0f};
    const dl::Vec3 far{0.0f, 1.0f, -60.0f};
    dl::cast::Placed p{"crowd_a", {11.0f, 1.0f, -26.0f}, 0.0f, 0.0f, true, 1u, dl::stand::Idle::Watch};
    dl::cast::WatchStage(p, singer, far, 2.4f);
    CHECK(p.glad && p.watches && p.watched.z == singer.z && p.headTurn < -0.1f && p.headTurn > -0.7854f);
    dl::cast::Placed met{"crowd_a", {11.0f, 1.0f, -26.0f}, 0.0f, 0.3f, true, 1u, dl::stand::Idle::Watch};
    dl::cast::WatchStage(met, singer, {12.0f, 1.0f, -26.0f}, 2.4f);
    CHECK(met.glad && met.headTurn == 0.3f && met.watched.x == 12.0f && met.watched.y == 2.4f);
    dl::cast::Placed stair{"crowd_h", {28.5f, 10.7f, -1.6f}, 0.0f, 0.0f, true, 1u};
    dl::cast::WatchStage(stair, singer, far, 2.4f);
    CHECK(!stair.glad && !stair.watches);
    dl::cast::Placed away{"crowd_b", {11.0f, 1.0f, -26.0f}, 3.14f, 0.0f, true, 1u, dl::stand::Idle::Watch};
    dl::cast::WatchStage(away, singer, far, 2.4f);
    CHECK(away.glad && !away.watches);
    // who listens is calm and keeps the eyes on the singer, also with Nagi beside them
    dl::cast::Placed calm{"gou", {11.0f, 1.0f, -26.0f}, 0.0f, 0.0f, true, 1u, dl::stand::Idle::Listen};
    dl::cast::WatchStage(calm, singer, {12.0f, 1.0f, -26.0f}, 2.4f);
    CHECK(calm.calm && !calm.glad && calm.watches && calm.watched.x == singer.x);
    CHECK(dl::cast::CalmOf("gou") >= 0.25f && dl::cast::CalmOf("gou") <= 0.5f);
}

void TestShown()
{
    using dl::stand::Idle;
    CHECK(std::string(dl::cast::ClipOf(Idle::Stand, false)) == "stand" && std::string(dl::cast::ClipOf(Idle::Sit, false)) == "sit");
    CHECK(std::string(dl::cast::ClipOf(Idle::Stand, true)) == "talk" && std::string(dl::cast::ClipOf(Idle::Sit, true)) == "sit_talk");
    CHECK(std::string(dl::cast::ClipOf(Idle::Talk, false)) == "talk" && std::string(dl::cast::ClipOf(Idle::Crouch, true)) == "crouch");
    const float teru = dl::cast::PhaseOf("teru");
    CHECK(teru >= 0.0f && teru < 1.0f && teru == dl::cast::PhaseOf("teru") && teru != dl::cast::PhaseOf("suzu"));
    const dl::cast::Placed sora{"sora", {}, 0.0f, 0.0f, false, 1u, Idle::Stand};
    const dl::cast::Placed kochi{"kochi", {}, 0.0f, 0.0f, false, 1u, Idle::Sit};
    const dl::cast::Placed suzu{"suzu", {}, 0.0f, 0.0f, false, 1u, Idle::Stand};
    CHECK(dl::cast::PlaceholderHeight(kochi) < dl::cast::PlaceholderHeight(sora));
    CHECK(dl::cast::PlaceholderHeight(sora) < dl::cast::PlaceholderHeight(suzu));
}

std::string ActsOf(const std::string& name, int acts, int rounds)
{
    dl::cast::ActClock clock(name);
    std::string out;
    for (int i = 0; i < rounds; ++i)
    {
        out += static_cast<char>('0' + clock.Next(acts));
    }
    return out;
}

void TestActs()
{
    std::set<std::string> kinds;
    const char* const people[] = {"suzu", "teru", "kochi", "gou", "captain", "shelter", "crowd_a", "crowd_b", "crowd_c", "crowd_d", "crowd_e", "crowd_f", "crowd_g"};
    for (const char* name : people)
    {
        const std::string row = ActsOf(name, 2, 60);
        kinds.insert(row.substr(0, 12));
        CHECK(row == ActsOf(name, 2, 60));
        CHECK(row.find("00") == std::string::npos && row.find("0") != std::string::npos); // two rounds without an act at most, and not one at every round
        CHECK(row.find("1") != std::string::npos && row.find("2") != std::string::npos);
        char last = '0';
        for (const char c : row)
        {
            CHECK(c == '0' || c != last);
            last = c == '0' ? last : c;
        }
        CHECK(ActsOf(name, 0, 20) == std::string(20, '0')); // nobody has to have acts
        CHECK(ActsOf(name, 1, 20).find("2") == std::string::npos);
    }
    CHECK(kinds.size() == std::size(people));
}

void TestListeners()
{
    using dl::stand::Idle;
    const dl::cast::Placed suzu{"suzu", {10.0f, 1.6f, -23.15f}, 3.5f, 0.0f, true, 1u, Idle::Stand};
    dl::cast::Placed one{"crowd_a", {11.0f, 1.0f, -25.1f}, -0.17f, 0.0f, true, 1u, Idle::Stand};
    std::vector<dl::cast::Placed> people = {one, suzu};
    CHECK(dl::cast::HeardBy(one, people) == &people[1] && dl::cast::HeardBy(people[1], people) == nullptr);
    one.states = 2u; // in another moment
    CHECK(dl::cast::HeardBy(one, people) == nullptr);
    one.states = 1u;
    one.yaw = 3.0f; // the back to her
    CHECK(dl::cast::HeardBy(one, people) == nullptr);
    one.yaw = -0.17f;
    one.feet.z = -33.0f; // too far off
    CHECK(dl::cast::HeardBy(one, people) == nullptr);
}

/// From clip to clip, and back again; a figure that is set down somewhere else within a change has nothing to go back to.
void TestChanges()
{
    struct Playing
    {
        const char* loop = nullptr;
        float cycle = 0.0f;
    };
    const char* const stand = "stand";
    const char* const talk = "talk";
    dl::ClipChange<Playing> plays;
    plays.To({stand, 0.4f});
    CHECK(plays.now.loop == stand && !plays.Mixes()); // nothing before it: no change to be seen
    plays.To({talk, 0.1f});
    CHECK(plays.now.loop == talk && plays.before.loop == stand && plays.Mixes());
    const float share = plays.MoveOn(0.1f, 0.3f);
    plays.To({stand, 0.9f}); // back before it is through
    CHECK(plays.now.loop == stand && plays.now.cycle == 0.4f && plays.before.loop == talk);
    CHECK(std::fabs(plays.MoveOn(0.0f, 0.3f) - (1.0f - share)) < 1.0e-5f);
    // a time jump within the change, and then the clip from before it: without Clear the empty one became `before`, and the next
    // frame read its clip
    plays.Clear();
    plays.To({talk, 0.0f});
    CHECK(plays.now.loop == talk && (!plays.Mixes() || plays.before.loop != nullptr));
}

void TestData()
{
    std::string text;
    std::string error;
    std::set<std::string> known;
    for (const char* file : {"data/people.tsv", "data/opening.tsv", "data/ending.tsv"})
    {
        CHECK(dl::tsv::ReadFile(file, text, error));
        dl::tsv::EachRow(text, [&](const std::vector<std::string>& cells, int)
        {
            known.insert(cells[0] == "figure" && cells.size() > 1 ? cells[1] : cells[0]);
            return true;
        });
    }
    std::vector<dl::cast::Member> list;
    CHECK(dl::tsv::ReadFile("data/cast.tsv", text, error) && dl::cast::Parse(text, list, error));
    CHECK(!list.empty());
    for (const dl::cast::Member& m : list)
    {
        CHECK(known.count(m.name) == 1);
    }
}

} // namespace

int main()
{
    // who is drawn in part: one on the line from the camera to her, or in the camera; not one beside it, behind it, or beside her
    const dl::Vec3 eye{0.0f, 2.0f, 0.0f};
    const dl::Vec3 her{0.0f, 1.5f, 3.0f};
    CHECK(dl::cast::SeenShare(eye, her, {0.2f, 0.0f, 1.5f}) == dl::cast::kGhost && dl::cast::SeenShare(eye, her, {0.0f, 0.5f, 0.1f}) == dl::cast::kGhost);
    CHECK(dl::cast::SeenShare(eye, her, {0.6f, 0.0f, 1.5f}) == 1.0f && dl::cast::SeenShare(eye, her, {0.0f, 0.5f, -1.0f}) == 1.0f);
    CHECK(dl::cast::SeenShare(eye, her, {0.0f, 0.0f, 2.8f}) == 1.0f && dl::cast::SeenShare(eye, her, {0.0f, -4.0f, 1.5f}) == 1.0f); // the last on the floor below
    CHECK(dl::cast::SeenShare(her, her, {0.0f, 0.0f, 3.0f}) == 1.0f);
    // a scene for two: the move once, then the loop round and round
    CHECK(dl::cast::SceneTime(0.0f, 3.6f, 6.0f).in && dl::cast::SceneTime(3.5f, 3.6f, 6.0f).in);
    CHECK(!dl::cast::SceneTime(3.6f, 3.6f, 6.0f).in && dl::cast::SceneTime(3.6f, 3.6f, 6.0f).seconds == 0.0f);
    CHECK(std::fabs(dl::cast::SceneTime(10.6f, 3.6f, 6.0f).seconds - 1.0f) < 1.0e-4f);
    CHECK(!dl::cast::SceneTime(0.0f, 0.0f, 6.0f).in); // without a move the loop begins at once
    TestParse();
    TestShown();
    TestStage();
    TestActs();
    TestListeners();
    TestChanges();
    TestData();
    std::printf("cast: %d checks passed, %d failed\n", g_checks - g_failed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
