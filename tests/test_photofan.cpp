// test_photofan.cpp - tests of the photos in Nagi's hand (no window, no GPU): src/render/PhotoFan.h.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_photofan.cpp src/core/Config.cpp -o test_photofan
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only photofan
// What is checked:
//   1. the layout: in two window shapes every card's middle is on the screen, the cards go left to right, the chosen one
//      stands higher and upright, and a fan that is down is below the window
//   2. the hand: it ends at both sides, a new card is seen from the front, the last choice is remembered
//   3. showing: the answer comes once, after the flight and the hold; a talk that ends drops the photo
//   4. drawing: nothing while it is down, a picture where there is one
// Returns 1 when a check fails.
#include "check.h"
#include "faces.h"
#include "render/PhotoFan.h"

#include <cstdio>
#include <memory>

namespace
{

using namespace dl;
using photofan::Card;
using photofan::Fan;

void TestLayout()
{
    for (const float width : {1600.0f, 1024.0f})
    {
        const float height = width == 1600.0f ? 900.0f : 768.0f;
        float before = 0.0f;
        for (int i = 0; i < 10; ++i)
        {
            const Card low = photofan::CardInHand(i, 10, i < 5 ? 9.0f : 0.0f, 1.0f, width, height);
            const Card high = photofan::CardInHand(i, 10, static_cast<float>(i), 1.0f, width, height);
            CHECK(low.x > before && low.x < width && low.y - 0.5f * low.h < height);
            CHECK(high.y < low.y && high.angle == 0.0f && high.h > low.h && high.y + 0.5f * high.h < height);
            const Card down = photofan::CardInHand(i, 10, static_cast<float>(i), 0.0f, width, height);
            CHECK(down.y - 0.5f * down.h > height);
            before = low.x;
        }
        const float gap = photofan::CardInHand(4, 10, 9.0f, 1.0f, width, height).x - photofan::CardInHand(3, 10, 9.0f, 1.0f, width, height).x;
        CHECK(photofan::CardInHand(4, 10, 3.0f, 1.0f, width, height).x - photofan::CardInHand(3, 10, 3.0f, 1.0f, width, height).x >
              1.2f * gap); // the neighbour moves aside
        const Card middle = photofan::CardShown(photofan::CardInHand(9, 10, 9.0f, 1.0f, width, height), 1.0f, width, height);
        CHECK(std::fabs(middle.x - 0.5f * width) < 0.01f && middle.y - 0.5f * middle.h > 0.0f);
    }
}

void TestHand()
{
    Fan fan;
    CHECK(!fan.Show() && fan.Update(0.1f) == -1 && !fan.OnScreen());
    fan.Raise(0);
    CHECK(!fan.Raised());
    fan.Raise(3);
    fan.Choose(-1);
    CHECK(fan.Raised() && fan.Chosen() == 0);
    fan.TurnOver();
    CHECK(fan.Back());
    fan.Choose(1);
    CHECK(fan.Chosen() == 1 && !fan.Back());
    fan.Choose(1);
    fan.Choose(1);
    CHECK(fan.Chosen() == 2);
    fan.PutAway();
    fan.Update(1.0f);
    CHECK(!fan.OnScreen());
    fan.Raise(3);
    CHECK(fan.Chosen() == 2);
}

void TestShow()
{
    Fan fan;
    fan.Raise(3);
    fan.Choose(1);
    CHECK(fan.Show() && fan.Showing() && !fan.Raised());
    int answers = 0;
    float when = 0.0f;
    for (int k = 1; k <= 200; ++k)
    {
        const int photo = fan.Update(0.01f);
        if (photo >= 0)
        {
            ++answers;
            when = 0.01f * static_cast<float>(k);
            CHECK(photo == 1 && !fan.Showing() && fan.OnScreen());
        }
    }
    CHECK(answers == 1 && std::fabs(when - photofan::kFlight - photofan::kHold) < 0.02f && !fan.OnScreen());
    fan.Raise(3);
    fan.Show();
    fan.Update(0.1f);
    fan.Drop();
    CHECK(!fan.Showing() && fan.Update(2.0f) == -1);
}

void TestDraw()
{
    const std::vector<pages::AlbumPhoto> photos = {{"N1", true, "back", "a.png"}, {"N2", false, "", ""}, {"E1", false, "", ""}};
    const auto batch = std::make_unique<OverlayBatch>();
    Fan fan;
    fan.Draw(*batch, photos, 1600.0f, 900.0f);
    CHECK(batch->Count() == 0);
    fan.Raise(3);
    fan.Update(1.0f);
    fan.Draw(*batch, photos, 1600.0f, 900.0f);
    int pictures = 0;
    for (const OverlayRun& run : batch->Runs())
    {
        pictures += run.picture == "a.png" ? 1 : 0;
    }
    CHECK(batch->Count() > 0 && pictures == 1);
    fan.TurnOver();
    batch->Clear();
    fan.Draw(*batch, photos, 1600.0f, 900.0f);
    for (const OverlayRun& run : batch->Runs())
    {
        CHECK(run.picture != "a.png"); // its back
    }
}

} // namespace

int main()
{
    OverlayBatch::SetFace(Face::Dot12);
    InBothFaces([&] { TestLayout(); });
    InBothFaces([&] { TestHand(); });
    InBothFaces([&] { TestShow(); });
    InBothFaces([&] { TestDraw(); });
    std::printf("photofan: %d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
