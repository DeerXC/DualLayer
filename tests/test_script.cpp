// test_script.cpp - tests of the script of a played run (no window, no GPU): src/app/Script.h.
// What is checked: the key names give the virtual-key codes of winuser.h; a tap is a down and an up 6 frames later;
// the steps come out sorted by frame and keep their order within a frame; a report keeps its whole label; comments and
// empty lines are skipped; a line that cannot be read, and a script that does not end with a close, are refused with
// the number of the line.
// Returns 1 when a check fails.

#include "check.h"
#include "app/Script.h"

#include <cstdio>
#include <string>
#include <vector>

namespace
{

using dl::script::Step;

void TestKeys()
{
    CHECK(dl::script::KeyCode("W") == 'W' && dl::script::KeyCode("w") == 'W' && dl::script::KeyCode("7") == '7');
    CHECK(dl::script::KeyCode("SPACE") == 0x20 && dl::script::KeyCode("TAB") == 0x09);       // VK_SPACE, VK_TAB
    CHECK(dl::script::KeyCode("SHIFT") == 0x10 && dl::script::KeyCode("CONTROL") == 0x11);   // VK_SHIFT, VK_CONTROL
    CHECK(dl::script::KeyCode("LEFT") == 0x25 && dl::script::KeyCode("DOWN") == 0x28);       // VK_LEFT, VK_DOWN
    CHECK(dl::script::KeyCode("MOUSELEFT") == 0x01 && dl::script::KeyCode("MOUSERIGHT") == 0x02); // VK_LBUTTON, VK_RBUTTON
    CHECK(dl::script::KeyCode("F1") == 0x70 && dl::script::KeyCode("F9") == 0x78 && dl::script::KeyCode("F12") == 0x7B);
    CHECK(dl::script::KeyCode("F13") == 0 && dl::script::KeyCode("F09") == 0 && dl::script::KeyCode("F") == 'F');
    CHECK(dl::script::KeyCode("ESCAPE") == 0x1B && dl::script::KeyCode("") == 0 && dl::script::KeyCode("+") == 0);
}

void TestParse()
{
    std::vector<Step> steps;
    std::string error;
    const std::string text = "# the smoke run\n"
                             "\n"
                             "120 report start of the walk   \n"
                             "100 tap F\n"
                             "100 down W   # with D: along the pier\n"
                             "150 resize 1000 700\r\n"
                             "180 picture build/a b.png\n"
                             "181 trace build/t.tsv\n"
                             "200 close\n";
    CHECK(dl::script::Parse(text, steps, error));
    CHECK(steps.size() == 8);
    if (steps.size() == 8)
    {
        CHECK(steps[0].frame == 100 && steps[0].kind == Step::Kind::Down && steps[0].key == 'F'); // the tap's down ...
        CHECK(steps[1].frame == 100 && steps[1].kind == Step::Kind::Down && steps[1].key == 'W'); // ... before the W of the same frame
        CHECK(steps[2].frame == 100 + dl::script::kTapFrames && steps[2].kind == Step::Kind::Up && steps[2].key == 'F');
        CHECK(steps[3].frame == 120 && steps[3].kind == Step::Kind::Report && steps[3].label == "start of the walk");
        CHECK(steps[4].kind == Step::Kind::Resize && steps[4].width == 1000 && steps[4].height == 700);
        CHECK(steps[5].frame == 180 && steps[5].kind == Step::Kind::Picture && steps[5].label == "build/a b.png");
        CHECK(steps[6].frame == 181 && steps[6].kind == Step::Kind::Trace && steps[6].label == "build/t.tsv");
        CHECK(steps[7].frame == 200 && steps[7].kind == Step::Kind::Close);
    }

    const auto refused = [&](const std::string& bad, const char* says)
    {
        std::vector<Step> none;
        std::string why;
        const bool ok = dl::script::Parse(bad, none, why);
        CHECK(!ok && why.find(says) != std::string::npos);
        if (ok || why.find(says) == std::string::npos)
        {
            std::printf("  refused? '%s' said '%s'\n", bad.c_str(), why.c_str());
        }
    };
    refused("10 tap ENTER\n20 close\n", "line 1: no key called 'ENTER'");
    refused("10 look 5\n20 close\n", "line 1: look DX DY");
    refused("10 wheel\n20 close\n", "line 1: wheel N");
    refused("10 click 5\n20 close\n", "line 1: click X Y");
    refused("10 report\n20 close\n", "line 1: report LABEL");
    refused("10 costs\n20 close\n", "line 1: costs LABEL");
    refused("10 picture\n20 close\n", "line 1: picture FILE");
    refused("10 close\nten tap W\n", "line 2: no frame");
    refused("-5 tap W\n20 close\n", "line 1: a frame of 0 or more");
    refused("10 resize 20 700\n20 close\n", "line 1: resize W H");
    refused("10 walk\n20 close\n", "line 1: walk FILE");
    refused("10 put 1 2 3 4\n20 close\n", "line 1: put X Y Z YAW PITCH");
    std::vector<Step> mouse;
    std::string fine;
    CHECK(Parse("10 look -5 7\n11 wheel -2\n12 click 30 40\n20 close\n", mouse, fine) && mouse[0].width == -5 && mouse[0].height == 7 &&
          mouse[1].kind == Step::Kind::Wheel && mouse[1].width == -2 && mouse[2].kind == Step::Kind::Click && mouse[2].height == 40);
    std::vector<Step> put;
    std::string none;
    CHECK(Parse("10 put -1.5 2 3 0.5 -0.25\n20 close\n", put, none) && put[0].kind == Step::Kind::Put && put[0].place[0] == -1.5f &&
          put[0].place[4] == -0.25f);
    refused("10 eye 1 2 3 4 5 6\n20 close\n", "line 1: eye X Y Z X Y Z SECONDS");
    refused("10 deed 12 1\n20 close\n", "line 1: deed NUMBER LOOPS_A_SECOND, the number 0 to 9");
    refused("10 overlay 2\n20 close\n", "line 1: overlay 0 or 1");
    refused("10 pad 1 0 0\n20 close\n", "line 1: pad BUTTONS LX LY RX RY");
    std::vector<Step> film;
    refused("10 speech 2\n20 close\n", "line 1: speech 0 or 1");
    CHECK(Parse("10 speech 1\n20 close\n", film, none) && film[0].kind == Step::Kind::Speech && film[0].width == 1);
    CHECK(Parse("10 deed 8 0.7\n20 close\n", film, none) && film[0].kind == Step::Kind::Deed && film[0].place[0] == 8.0f && film[0].place[1] == 0.7f);
    CHECK(Parse("5 overlay 0\n10 eye 1 2 3 4 5 6 2.5\n20 close\n", film, none) && film[0].kind == Step::Kind::Overlay && film[0].width == 0 &&
          film[1].kind == Step::Kind::Eye && film[1].place[3] == 4.0f && film[1].place[6] == 2.5f);
    refused("10 jump\n20 close\n", "line 1: nothing called 'jump'");
    refused("10 tap W\n", "the last step must be a close");
    refused("10 close\n10 tap W\n", "the last step must be a close"); // the tap's up comes after the close
    refused("", "the last step must be a close");
}

} // namespace

int main()
{
    TestKeys();
    TestParse();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
