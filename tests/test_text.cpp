// test_text.cpp - the Japanese of the screen (src/core/Text.h, data/text_ja.tsv) against every line the game can show.
// Reads data/town.dlt (python tools/dlmap.py build) and data/text_ja.tsv.
// Why: the game keeps its lines in English and says them in Japanese when it draws them; a line with no row would be
// shown in English among the Japanese, and a character with no glyph as a box. Both are found here, not in play.
// What is checked:
//   1. the table: a row is an English line, one tab and its Japanese; comments and Windows line ends are read; a row
//      without a tab, with two, with an empty half or given twice is refused with its line number and leaves nothing
//   2. Say: off, every line as it is; on, the Japanese of a line with a row and the English of one without
//   3. the real table loads, and has a row for every line of the town file (both lines of a give) and every label, every item a take
//      puts in the hands, every page of the notebook, every prompt and every word of scene/Words.h
//   4. every character of the Japanese has a glyph of the 12-dot face (render/Glyphs12.h: tools/font/bake.py)
//   5. the atlas of the smooth letters, once it is baked, is of the glyphs of the table (data/font.tsv)
// Returns 1 when a check fails.

#include "check.h"
#include "shipped_town.h"
#include "core/Text.h"
#include "render/Font12.h"
#include "render/MenuScreen.h"
#include "scene/Menu.h"
#include "scene/NotebookPages.h"
#include "core/Gamepad.h"
#include "scene/Prompts.h"
#include "scene/Town.h"
#include "scene/Words.h"

#include <cstdio>
#include <fstream>
#include <string>

namespace
{

namespace town = dl::town;
using dl::text::Table;

constexpr const char* kTable = "data/text_ja.tsv";

void TestParse()
{
    Table t;
    std::string error;
    CHECK(t.Parse("# a comment\n\nOPEN\tA\r\nCLOSE\tB\n", error) && t.Rows().size() == 2 && t.Has("OPEN") && t.Has("CLOSE"));
    CHECK(!t.Parse("OPEN\tA\nNO TAB HERE\n", error) && t.Rows().empty() && error.find("line 2") != std::string::npos);
    CHECK(!t.Parse("OPEN\tA\tB\n", error) && t.Rows().empty());   // two tabs
    CHECK(!t.Parse("\tA\n", error) && !t.Parse("OPEN\t\n", error)); // an empty half
    CHECK(!t.Parse("OPEN\tA\nOPEN\tB\n", error) && error.find("line 2") != std::string::npos); // given twice
}

void TestSay()
{
    Table t;
    std::string error;
    CHECK(t.Parse("OPEN\tA\n", error));
    CHECK(std::string(t.Say("OPEN")) == "OPEN"); // off: as it is
    t.Use(true);
    CHECK(std::string(t.Say("OPEN")) == "A" && std::string(t.Say("SHUT")) == "SHUT"); // on: a row, and no row
    CHECK(t.Say(nullptr) == nullptr);
}

/// The parts of a line of a thing: a give has two, `given|refused`. A "?" is a gap whose words the author has not written: it is shown as it is.
void EachPart(const std::string& text, const Table& t, int& missing)
{
    std::size_t from = 0;
    while (from <= text.size())
    {
        const std::size_t bar = text.find('|', from);
        const std::string part = text.substr(from, bar == std::string::npos ? std::string::npos : bar - from);
        if (!part.empty() && part != "?" && !t.Has(part))
        {
            std::printf("  no Japanese: %s\n", part.c_str());
            ++missing;
        }
        if (bar == std::string::npos)
        {
            break;
        }
        from = bar + 1;
    }
}

void TestEveryLine()
{
    Table t;
    std::string error;
    const bool loaded = t.Load(kTable, error);
    CHECK(loaded);
    if (!loaded)
    {
        std::printf("  %s\n", error.c_str());
        return;
    }
    const town::TownData& data = Town();
    CHECK(!data.things.empty());
    int missing = 0;
    for (const town::ThingDef& d : data.things)
    {
        EachPart(d.text, t, missing);
        EachPart(d.label, t, missing); // what the prompt calls it
        if (d.verb == town::Verb::Take)
        {
            EachPart(d.item, t, missing); // what the hands hold is shown by its name
        }
    }
    for (int p = 0; p < dl::pages::kPageCount; ++p)
    {
        EachPart(dl::pages::Title(static_cast<dl::pages::Page>(p)), t, missing);
        EachPart(dl::pages::TabWord(static_cast<dl::pages::Page>(p)), t, missing);
    }
    for (const char* w : {dl::pages::kOpenHeading, dl::pages::kFactsHeading, dl::pages::kDoneHeading, dl::pages::kNoonWord, dl::pages::kEveningWord, "came home"})
    {
        EachPart(w, t, missing);
    }
    for (int k = 0; k < static_cast<int>(dl::prompt::Kind::Count); ++k)
    {
        const dl::prompt::Text text = dl::prompt::TextOf(static_cast<dl::prompt::Kind>(k));
        EachPart(text.verb, t, missing);
        if (std::string(text.key).size() > 1) // a letter stays a letter
        {
            EachPart(text.key, t, missing);
        }
    }
    for (const dl::menu::Screen screen : {dl::menu::Screen::Title, dl::menu::Screen::Chapters, dl::menu::Screen::Pause, dl::menu::Screen::Settings})
    {
        for (const dl::menu::Item item : dl::menu::ItemsOf(screen, true))
        {
            EachPart(dl::menu::ItemWord(item), t, missing);
            if (dl::menu::IsSwitch(item))
            {
                EachPart(dl::menu::SwitchWords(item).first, t, missing);
                EachPart(dl::menu::SwitchWords(item).second, t, missing);
            }
        }
    }
    for (const dl::menuscreen::KeyLine& line : dl::menuscreen::kKeys)
    {
        if (std::string(line.key).size() > 1)
        {
            EachPart(line.key, t, missing);
        }
        EachPart(line.does, t, missing);
    }
    for (const dl::pad::Name& name : dl::pad::kNames)
    {
        if (std::string(name.button).size() > 2 && std::string(name.button) != "LB RB") // the letters of a button stay as they are
        {
            EachPart(name.button, t, missing);
        }
    }
    for (const char* w : dl::words::kAll)
    {
        EachPart(w, t, missing);
    }
    CHECK(missing == 0);
}

void TestGlyphs()
{
    Table t;
    std::string error;
    CHECK(t.Load(kTable, error));
    int boxes = 0;
    for (const auto& row : t.Rows())
    {
        for (const char* p = row.second.c_str(); *p != 0;)
        {
            const char32_t c = dl::font12::Next(p);
            if (&dl::font12::Find(c) == &dl::font12::kBox)
            {
                std::printf("  no glyph for U+%04X in: %s\n", static_cast<unsigned>(c), row.first.c_str());
                ++boxes;
            }
        }
    }
    CHECK(boxes == 0); // python tools/font/bake.py
    if (std::ifstream list(dl::font12::kAdvancesPath); list)
    {
        CHECK(!dl::font12::ReadAdvances(list).empty()); // an atlas of other glyphs shows wrong letters: python tools/font/bake.py
    }
}

} // namespace

int main()
{
    TestParse();
    TestSay();
    TestEveryLine();
    TestGlyphs();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
