// test_motiongraph.cpp - tests of the table of motions (src/render/MotionGraph.h; no window, no GPU, no clips).
//   g++ -std=c++20 -Wall -Wextra -I src tests/test_motiongraph.cpp src/render/MotionGraph.cpp -o test_motiongraph
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only motiongraph
// What is checked: nodes, groups and edges read with their fields; the first edge whose conditions all hold is taken, in
// the order of the file, never one into the node itself, and an edge from * leaves any node; <, >= and = compare as they
// say; a word that is not known, a node named twice, a clock without its clip, an edge to a node that is not there are
// refused with the line in the message and the graph unchanged; the shipped graph reads, every node can be reached from
// the first and left again, and every twin has its other.
// Returns 1 when a check fails.
#include "check.h"
#include "render/MotionGraph.h"

#include <cstdio>
#include <set>

namespace
{

constexpr char kSmall[] = "# a comment\n"
                          "node stand clip=- clock=gait\n"
                          "node hop clip=hop_l clock=time ik=0 lean=0 hands=1 stance=r phase=0.5  # and another\n"
                          "node land clip=- clock=gait dip=1\n"
                          "\n"
                          "group down stand,land\n"
                          "edge down hop fade=0.1 wish>=2 stance=1\n"
                          "edge * land fade=0.2 land>=0.5\n"
                          "edge hop,land stand land<0.5\n";

dl::GraphValues With(dl::GraphValue a, float x, dl::GraphValue b = dl::GraphValue::Count, float y = 0.0f)
{
    dl::GraphValues v{};
    v[static_cast<std::size_t>(a)] = x;
    if (b != dl::GraphValue::Count)
    {
        v[static_cast<std::size_t>(b)] = y;
    }
    return v;
}

void TestRead()
{
    dl::MotionGraph g;
    std::string error;
    CHECK(g.Parse(kSmall, error));
    CHECK(g.Nodes().size() == 3 && g.Edges().size() == 3 && g.Find("hop") == 1 && g.Find("down") == -1);
    const dl::MotionNode& hop = g.Nodes()[1];
    CHECK(hop.clip == "hop_l" && hop.clock == dl::MotionClock::Time && !hop.ik && !hop.lean && hop.hands && hop.stance == 1 && hop.phase == 0.5f);
    CHECK(g.Nodes()[0].clip.empty() && g.Nodes()[0].ik && g.Nodes()[0].lean && !g.Nodes()[0].hands && g.Nodes()[0].stance == -1 && g.Nodes()[2].dip);
    CHECK(g.Edges()[0].from.size() == 2 && g.Edges()[0].fade == 0.1f && g.Edges()[0].conditions.size() == 2);
}

void TestNext()
{
    dl::MotionGraph g;
    std::string error;
    CHECK(g.Parse(kSmall, error));
    using V = dl::GraphValue;
    const auto next = [&g](int at, const dl::GraphValues& v)
    {
        const dl::MotionEdge* e = g.Next(at, [&v](const dl::MotionEdge&) { return v; });
        return e != nullptr ? e->to : -1;
    };
    CHECK(next(0, With(V::Wish, 2.0f, V::Stance, 1.0f)) == 1);  // >= takes its limit, both hold
    CHECK(next(0, With(V::Wish, 1.9f, V::Stance, 1.0f)) == -1); // one does not
    CHECK(next(0, With(V::Wish, 3.0f, V::Stance, 0.0f)) == -1);
    CHECK(next(1, With(V::Land, 0.5f)) == 2);  // from *; < leaves its limit out
    CHECK(next(2, With(V::Land, 0.5f)) == -1); // not into itself
    CHECK(next(2, With(V::Land, 0.4f)) == 0);
    dl::GraphValues both = With(V::Wish, 3.0f, V::Stance, 1.0f);
    both[static_cast<std::size_t>(V::Land)] = 1.0f;
    CHECK(next(0, both) == 1); // the first line of two that hold
}

void TestRefused()
{
    dl::MotionGraph g;
    std::string error;
    CHECK(g.Parse(kSmall, error));
    const auto refused = [&g](const std::string& extra, const char* part)
    {
        std::string why;
        const bool ok = !g.Parse(std::string(kSmall) + extra, why) && why.find("line 10") != std::string::npos &&
                        why.find(part) != std::string::npos && g.Nodes().size() == 3 && g.Edges().size() == 3;
        if (!ok)
        {
            std::printf("  '%s': %s\n", extra.c_str(), why.c_str());
        }
        return ok;
    };
    CHECK(refused("state x\n", "state"));
    CHECK(refused("node hop clip=- clock=gait\n", "hop"));
    CHECK(refused("node x clip=- clock=time\n", "clip"));
    CHECK(refused("node x clip=y clock=noon\n", "noon"));
    CHECK(refused("node x clip=y clock=time colour=red\n", "colour"));
    CHECK(refused("edge stand nowhere fade=0.1\n", "nowhere"));
    CHECK(refused("edge nowhere stand fade=0.1\n", "nowhere"));
    CHECK(refused("edge stand hop mood=1\n", "mood"));
    CHECK(refused("edge stand hop wish>2\n", "wish>2"));
    CHECK(refused("edge stand hop wish>=fast\n", "fast"));
    CHECK(refused("group g nowhere\n", "nowhere"));
    dl::MotionGraph none;
    CHECK(!none.Parse("# nothing\n", error) && !none.Read("data/motion/none.graph", error));
}

void TestShipped()
{
    dl::MotionGraph g;
    std::string error;
    CHECK(g.Read("data/motion/player.graph", error));
    const std::size_t n = g.Nodes().size();
    std::set<int> reached = {0};
    for (std::size_t round = 0; round < n; ++round)
    {
        for (const dl::MotionEdge& e : g.Edges())
        {
            bool from = e.from.empty();
            for (const int k : e.from)
            {
                from = from || reached.count(k) > 0;
            }
            if (from)
            {
                reached.insert(e.to);
            }
        }
    }
    CHECK(reached.size() == n);
    for (std::size_t k = 0; k < n; ++k)
    {
        bool left = false;
        for (const dl::MotionEdge& e : g.Edges())
        {
            for (const int from : e.from)
            {
                left = left || from == static_cast<int>(k);
            }
        }
        CHECK(left); // by an edge of its own, not only by *
        const std::string& name = g.Nodes()[k].name;
        if (name.size() > 2 && name.compare(name.size() - 2, 2, "_l") == 0)
        {
            CHECK(g.Find(name.substr(0, name.size() - 1) + "r") >= 0);
        }
    }
}

} // namespace

int main()
{
    TestRead();
    TestNext();
    TestRefused();
    TestShipped();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
