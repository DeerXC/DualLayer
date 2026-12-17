// test_day.cpp - the progress of a game and its save (src/scene/Day.h; no window, no GPU).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_day.cpp src/core/Config.cpp -o test_day
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only day
// What is checked:
//   1. the records: flags, facts, talks by moment (a first meeting until one), photos (only the ten of the box),
//      things moved (the last place kept); a word that is not a name is refused and changes nothing
//   2. the save: written and read back, the same Day; a save written by hand (comments, Windows line ends, spaces) reads
//      and so does one with a UTF-8 byte-order mark in front
//   3. a save of another version, or with no version, is refused; so is one with a word that is not a record of its
//      kind, one cut short (in a list, or in the last list), one with a line that is not key = value, a misspelt key,
//      a key missing or a key twice; a refused save leaves the Day as it was
//   4. a save written to a file and read back from it; a file that is not there is refused; a save over an older one
//      leaves the new text and no .tmp, and the old file's bytes are never written over; a save into a folder that is
//      not there fails and makes nothing; a save in a folder named outside the system code page is written and read
// The files are made under build/tests/day_saves (git ignores build/) and removed at the end.
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Day.h"

#include <cstdio>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <string>
#include <system_error>

namespace
{

using dl::day::Day;
using dl::day::Moment;

void TestRecords()
{
    Day day;
    CHECK(day.Set("aerial") && day.Has("aerial") && !day.Has("stair"));
    CHECK(!day.Set("sea watch") && !day.Set("") && !day.Set("a:b")); // not names: refused
    CHECK(day.Flags().size() == 1);
    CHECK(day.Learn("storm_tonight") && day.Knows("storm_tonight") && !day.Knows("aerial"));
    CHECK(!day.Learn("storm tonight") && day.Facts().size() == 1);
    // talks by moment: the first meeting lasts until a talk in any moment
    CHECK(!day.Met("suzu"));
    CHECK(day.Talk("suzu", Moment::Noon));
    CHECK(day.Met("suzu") && day.Talked("suzu", Moment::Noon) && !day.Talked("suzu", Moment::Evening));
    CHECK(!day.Met("gou") && !day.Talk("", Moment::Night));
    // photos: only the ten of the tin box (DESIGN 3.13)
    CHECK(dl::day::Photos().size() == 10);
    CHECK(day.Enter("N2") && day.Entered("N2") && !day.Entered("N3"));
    CHECK(!day.Enter("N9") && !day.Entered("N9"));
    // things moved: where each was left last; never moved, ""
    CHECK(day.Where("cart").empty());
    CHECK(day.Move("cart", "quay") && day.Where("cart") == "quay");
    CHECK(day.Move("cart", "stair_foot") && day.Where("cart") == "stair_foot");
    CHECK(!day.Move("cart", "the quay") && day.Where("cart") == "stair_foot");
    // the moments' words
    Moment m = Moment::Night;
    CHECK(dl::day::MomentOf("evening", m) && m == Moment::Evening && !dl::day::MomentOf("dawn", m));
}

Day Full()
{
    Day day;
    day.Set("aerial");
    day.Set("awning");
    day.Learn("storm_tonight");
    day.Talk("suzu", Moment::Noon);
    day.Talk("suzu", Moment::Evening);
    day.Talk("kochi", Moment::Night);
    day.Enter("N1");
    day.Enter("E2");
    day.Move("bunting", "pole");
    return day;
}

void TestSave()
{
    const Day day = Full();
    Day read;
    std::string error;
    CHECK(read.Load(day.Save(), error));
    CHECK(read.Save() == day.Save());
    CHECK(read.Has("awning") && read.Knows("storm_tonight") && read.Talked("kochi", Moment::Night));
    CHECK(read.Entered("E2") && read.Where("bunting") == "pole");
    // an empty Day saves and reads as one
    Day none;
    CHECK(none.Load(Day().Save(), error) && none.Flags().empty() && !none.Met("suzu"));
    // written by hand: comments, Windows line ends, spaces round the words
    const std::string hand = "# a save\r\n[day]\r\nversion = 1\r\nflags =   stair  sea_watch \r\nfacts =\r\n"
                             "talked = gou:noon\r\n# nothing entered yet\r\nphotos =\r\nmoved = cart:quay\r\n"
                             "end = 1\r\n";
    Day handRead;
    CHECK(handRead.Load(hand, error));
    CHECK(handRead.Has("stair") && handRead.Has("sea_watch") && handRead.Talked("gou", Moment::Noon));
    CHECK(handRead.Where("cart") == "quay" && handRead.Facts().empty());
    // a UTF-8 byte-order mark in front, as Notepad may write one: skipped
    Day marked;
    CHECK(marked.Load("\xEF\xBB\xBF" + day.Save(), error) && marked.Save() == day.Save());
}

/// Full's save with the first `from` in it replaced by `to`: a whole save with one fault put in.
std::string Spoilt(const std::string& from, const std::string& to)
{
    std::string text = Full().Save();
    const std::size_t at = text.find(from);
    CHECK(at != std::string::npos);
    return text.replace(at, from.size(), to);
}

/// Full's save cut just before `word`, as a write that stopped half-way leaves it.
std::string Cut(const std::string& word)
{
    const std::string text = Full().Save();
    const std::size_t at = text.find(word);
    CHECK(at != std::string::npos);
    return text.substr(0, at);
}

void TestRefused()
{
    std::string error;
    const std::string saved = Full().Save();
    const std::string bad[] = {
        Spoilt("version = 1", "version = 2"),                 // another version
        Spoilt("version = 1\n", ""),                          // no version
        Spoilt("flags = aerial", "flags = aerial sea-watch"), // not a name
        Spoilt("kochi:night", "kochi:dawn"),                  // no such moment
        Spoilt("kochi:night", "kochi"),                       // not a pair
        Spoilt("photos = E2", "photos = N9"),                 // not a photo of the box
        Spoilt("bunting:pole", "bunting"),                    // not a pair
        Cut("kochi"),                                         // cut short in the talks
        Cut("bunting"),                                       // cut short in the last list
        Spoilt("[day]\n", "[day]\nstray words\n"),            // a line that is not key = value
        Spoilt("flags =", "flgs ="),                          // a misspelt key
        Spoilt("facts = storm_tonight\n", ""),                // a key missing
        Spoilt("facts =", "flags = stair\nfacts ="),          // flags twice
    };
    for (const std::string& text : bad)
    {
        Day day = Full();
        error.clear();
        CHECK(!day.Load(text, error) && !error.empty());
        CHECK(day.Save() == saved); // left as it was
    }
}

const std::string kFolder = "build/tests/day_saves"; ///< the files of TestFile, removed at its end

/// The bytes of the file at `path`.
std::string TextOf(const std::string& path)
{
    std::ifstream file(path, std::ios::binary);
    std::ostringstream all;
    all << file.rdbuf();
    return all.str();
}

void TestFile()
{
    std::filesystem::remove_all(kFolder); // what a stopped run may have left
    std::filesystem::create_directories(kFolder);
    const std::string path = kFolder + "/save.ini";
    const Day day = Full();
    CHECK(day.SaveFile(path));
    Day read;
    std::string error;
    CHECK(read.LoadFile(path, error) && read.Save() == day.Save());
    std::filesystem::remove(path);
    CHECK(!read.LoadFile(path, error) && error.find("cannot open") == 0);
    CHECK(read.Save() == day.Save()); // a missing file changes nothing
    // a save over an older one: the new text and no .tmp. A second name (a hard link) for the old file still reads
    // the old text, so the old file's bytes were never written over and a write stopped half-way could not harm them.
    const std::string older = kFolder + "/older.ini";
    CHECK(Day().SaveFile(path));
    std::error_code linked;
    std::filesystem::create_hard_link(path, older, linked);
    CHECK(!linked);
    CHECK(day.SaveFile(path));
    CHECK(TextOf(path) == day.Save() && !std::filesystem::exists(path + ".tmp"));
    CHECK(TextOf(older) == Day().Save());
    // into a folder that is not there: false, and nothing made
    const std::string missing = kFolder + "/no_such_folder";
    CHECK(!day.SaveFile(missing + "/save.ini") && !std::filesystem::exists(missing));
    // a folder named in katakana and Hangul (as a user's folder may be): the Japanese and the Chinese code pages have
    // no Hangul, so a narrow path could not name it there
    const std::filesystem::path wide = std::filesystem::path(kFolder) / L"\u30bb\u30fc\u30d6_\ud55c";
    std::filesystem::create_directories(wide);
    CHECK(day.SaveFile(wide / "save.ini"));
    Day wideRead;
    CHECK(wideRead.LoadFile(wide / "save.ini", error) && wideRead.Save() == day.Save());
    CHECK(!wideRead.LoadFile(wide / "none.ini", error) && error.find("cannot open") == 0);
    std::filesystem::remove_all(kFolder);
}

} // namespace

int main()
{
    TestRecords();
    TestSave();
    TestRefused();
    TestFile();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
