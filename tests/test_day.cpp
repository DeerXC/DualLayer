// test_day.cpp - the progress of a game and its save (src/scene/Day.h; no window, no GPU).
// What is checked:
//   1. the records: flags, facts, talks by moment (a first meeting until one), photos (only the ten of the box),
//      things moved by moment (a move carries forward from noon to evening to night, never back; the last place of
//      a moment kept); a word that is not a name is refused and changes nothing
//   2. the save: written and read back, the same Day; a save written by hand (comments, Windows line ends, spaces) reads
//      and so does one with a UTF-8 byte-order mark in front
//   3. a save of another version, or with no version, is refused; so is one with a word that is not a record of its
//      kind, one cut short (before its version line, named so; in a list; in the last list), one with a line that
//      is not key = value, a misspelt key, a key missing or a key twice; a refused save leaves the Day as it was
//   4. a save written to a file and read back from it; a file that is not there is refused; a save over an older one
//      leaves the new text and no .tmp, and the old file's bytes are never written over; a save into a folder that is
//      not there fails and makes nothing; a save whose .tmp cannot be renamed (a folder at its path) fails and leaves
//      no .tmp; a save in a folder named outside the system code page is written and read
// The files are made under build/tests/day_saves (git ignores build/) and removed at the end.
// Returns 1 when a check fails.

#include "check.h"
#include "app/GameStart.h"
#include "scene/Day.h"
// WHY windows.h after Day.h: windows.h defines ReplaceFile as a macro (ReplaceFileW), so a function of that name in
// Day.h could be called only where windows.h came first; its writer is named WriteWholeFile, and this order must build
// WHY only on Windows: the hosted runner builds the tests with g++ on Linux, which has no windows.h
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#endif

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

/// Where `thing` stands at noon, in the evening and in the night, split by spaces; "-" where it was never moved.
std::string Places(const Day& day, const std::string& thing)
{
    std::string out;
    for (Moment m : {Moment::Noon, Moment::Evening, Moment::Night})
    {
        const std::string place = day.Where(thing, m);
        out += (out.empty() ? "" : " ") + (place.empty() ? std::string("-") : place);
    }
    return out;
}

void TestRecords()
{
    Day day;
    CHECK(day.Set("aerial") && day.Has("aerial") && !day.Has("stair"));
    CHECK(!day.Set("sea watch") && !day.Set("") && !day.Set("a:b")); // not names: refused
    CHECK(day.Flags().size() == 1);
    CHECK(day.Learn("storm_tonight") && day.Knows("storm_tonight") && !day.Knows("aerial"));
    CHECK(!day.Learn("storm tonight") && day.Facts().size() == 1);
    // the facts keep the order she learned them in, over a save as well; one learned again stays where it was
    Day read;
    std::string error;
    CHECK(day.Learn("aerial_bent") && day.Learn("storm_tonight") && read.Load(day.Save(), error));
    CHECK(read.Trail() == std::vector<std::string>({"storm_tonight", "aerial_bent"}));
    // talks by moment: the first meeting lasts until a talk in any moment
    CHECK(!day.Met("suzu"));
    CHECK(day.Talk("suzu", Moment::Noon));
    CHECK(day.Met("suzu") && day.Talked("suzu", Moment::Noon) && !day.Talked("suzu", Moment::Evening));
    CHECK(!day.Met("gou") && !day.Talk("", Moment::Night));
    // photos: only the ten of the tin box (DESIGN 3.13)
    CHECK(dl::day::Photos().size() == 10);
    CHECK(day.Enter("N2") && day.Entered("N2") && !day.Entered("N3"));
    CHECK(!day.Enter("N9") && !day.Entered("N9"));
    // things moved, by moment (DESIGN 3.3): noon shows in all three, the evening in the evening and the night, the
    // night in the night only; never moved, ""
    CHECK(day.Where("cart", Moment::Noon).empty() && Places(day, "cart") == "- - -");
    CHECK(day.Move("cart", Moment::Noon, "quay") && Places(day, "cart") == "quay quay quay");
    CHECK(day.Move("barrow", Moment::Evening, "quay") && Places(day, "barrow") == "- quay quay");
    CHECK(day.Move("crate", Moment::Night, "pier") && Places(day, "crate") == "- - pier");
    // a later moment's move overrides an earlier one in that moment and after, never before
    CHECK(day.Move("cart", Moment::Evening, "stair_foot") && Places(day, "cart") == "quay stair_foot stair_foot");
    CHECK(day.Move("cart", Moment::Night, "well") && Places(day, "cart") == "quay stair_foot well");
    // moved again in one moment: the last place kept in it
    CHECK(day.Move("cart", Moment::Noon, "pier") && Places(day, "cart") == "pier stair_foot well");
    CHECK(!day.Move("cart", Moment::Noon, "the quay") && Places(day, "cart") == "pier stair_foot well");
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
    day.Move("bunting", Moment::Noon, "pole");
    day.Move("cart", Moment::Evening, "quay");
    day.Move("cart", Moment::Night, "stair_foot");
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
    CHECK(read.Entered("E2") && Places(read, "bunting") == "pole pole pole");
    CHECK(Places(read, "cart") == "- quay stair_foot"); // each move read back with its moment
    // an empty Day saves and reads as one
    Day none;
    CHECK(none.Load(Day().Save(), error) && none.Flags().empty() && !none.Met("suzu"));
    // written by hand: comments, Windows line ends, spaces round the words
    const std::string hand = "# a save\r\n[day]\r\nversion = 1\r\nflags =   stair  sea_watch \r\nfacts =\r\n"
                             "talked = gou:noon\r\n# nothing entered yet\r\nphotos =\r\nmoved = cart:evening:quay\r\n"
                             "end = 1\r\n";
    Day handRead;
    CHECK(handRead.Load(hand, error));
    CHECK(handRead.Has("stair") && handRead.Has("sea_watch") && handRead.Talked("gou", Moment::Noon));
    CHECK(Places(handRead, "cart") == "- quay quay" && handRead.Facts().empty());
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
        Spoilt("bunting:noon:pole", "bunting"),               // not thing:moment:place
        Spoilt("bunting:noon:pole", "bunting:pole"),          // no moment
        Spoilt("bunting:noon:pole", "bunting:dawn:pole"),     // no such moment
        Spoilt("bunting:noon:pole", "bunting:noon:po:le"),    // a place that is not a name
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
    // the fault named: a save cut before its version line (or empty) is cut short; one with only its version line
    // taken out has no version
    Day day;
    CHECK(!day.Load(Cut("version"), error) && error.find("cut short") != std::string::npos);
    CHECK(!day.Load("", error) && error.find("cut short") != std::string::npos);
    CHECK(!day.Load(Spoilt("version = 1\n", ""), error) && error == "the save has no version");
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
    // the writer itself, called with windows.h included (above)
    CHECK(dl::day::WriteWholeFile(path, day.Save()) && TextOf(path) == day.Save());
    CHECK(TextOf(older) == Day().Save());
    // into a folder that is not there: false, and nothing made
    const std::string missing = kFolder + "/no_such_folder";
    CHECK(!day.SaveFile(missing + "/save.ini") && !std::filesystem::exists(missing));
    // a save whose .tmp is written but cannot take the save's place (a folder stands at its path): false, the .tmp
    // removed, the folder and its file as they were. A folder that is not there fails before any .tmp is made, so
    // only this case reaches the removal of the .tmp.
    const std::string blocked = kFolder + "/blocked.ini";
    std::filesystem::create_directories(blocked);
    CHECK(Day().SaveFile(blocked + "/inside.ini"));
    CHECK(!day.SaveFile(blocked) && !std::filesystem::exists(blocked + ".tmp"));
    CHECK(std::filesystem::is_directory(blocked) && TextOf(blocked + "/inside.ini") == Day().Save());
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

/// The chapters of the title's menu are saves written by hand (src/app/GameStart.h): each is read as a save is, holds the photo of the
/// lesson, and is what the game would write.
void TestChapters()
{
    for (const dl::GameStart start : {dl::GameStart::FirstThread, dl::GameStart::FreePart, dl::GameStart::Finale})
    {
        Day day;
        std::string error;
        CHECK(day.LoadFile(dl::ChapterFile(start), error));
        CHECK(day.Entered("N1") && day.Has("aerial") == (start != dl::GameStart::FirstThread));
        CHECK(day.Save() == TextOf(dl::ChapterFile(start)));
        CHECK(day.Has("secret_told") == (start != dl::GameStart::FirstThread)); // Kochi was asked to keep it: nobody after him is greeted as the first
    }
    CHECK(dl::ChapterFile(dl::GameStart::Continue) == nullptr);
}

} // namespace

/// What a photo of a moment can show: a change of noon is seen at noon and in the evening, one of the evening not at noon.
void TestSeen()
{
    Day day;
    const std::string noon = day.Seen(Moment::Noon);
    const std::string evening = day.Seen(Moment::Evening);
    CHECK(noon != evening);
    CHECK(day.Move("bunting_line", Moment::Evening, "lamp_pole"));
    CHECK(day.Seen(Moment::Noon) == noon && day.Seen(Moment::Evening) != evening);
    CHECK(day.Move("bunting_line", Moment::Noon, "lamp_pole"));
    CHECK(day.Seen(Moment::Noon) != noon);
    // what she knows and whom she met stands in no picture; a flag may
    const std::string before = day.Seen(Moment::Noon);
    CHECK(day.Learn("aerial_bent") && day.Talk("kochi", Moment::Evening) && day.Enter("E2") && day.Seen(Moment::Noon) == before);
    CHECK(day.Set("stair") && day.Seen(Moment::Noon) != before);
}

int main()
{
    TestRecords();
    TestSeen();
    TestSave();
    TestRefused();
    TestFile();
    TestChapters();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
