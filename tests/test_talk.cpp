// test_talk.cpp - what the people say (src/scene/Talk.h; data/people.tsv, data/talk.tsv; no window, no GPU).
// Why: a talk is data the author edits; a name that is no one, a flag that nothing sets or a character with no glyph
// would show only in play, as a talk never said or a box on the screen. They are found here.
// What is checked:
//   1. the people: a name, one tab and the name shown; a name given twice, not a name or not in small letters is
//      refused with its line
//   2. the talks: entries of several lines, their moment, conditions, effects and faces read; each fault (columns, a
//      person or speaker who is no one, a moment, a condition, a photo not of the box, an effect, an id used apart,
//      the entry's columns on a later row, an empty line, a fact asked for that no entry teaches) refused with its
//      line number, and nothing kept
//   3. the pick: the first entry whose conditions hold, by moment, first meeting, talks before, the photo shown
//      (that one before any), flags and facts and their "not"; the effects set on the Day and the talk noted; the
//      flags a talk waits on that nothing sets (NeverSet)
//   4. an entry for every person (person *): written out for each person but Nagi and Sora (the made people hold a
//      Sora too) in its place, its speaker * the person met; the first meeting with each says it
//   5. a load of both files: a reload with one broken file keeps the tables before whole; a file with a UTF-8
//      byte-order mark reads as one without (the files are made under build/tests/talk_load, which git ignores, and
//      removed at the end)
//   6. the real files: they load; the first meeting with each person but Nagi and Sora says the secret at noon and
//      in the evening, never at night, and a person met first at night is met (first: no talk in any moment); every
//      flag a talk waits on is set by a talk or a thread; in the evening after a talk at noon a photo shown is
//      answered before the remembered words; every character of the lines and the names shown has a glyph of the
//      12-dot face (render/Glyphs12.h: python tools/font/bake.py)
// Returns 1 when a check fails.

#include "check.h"
#include "render/Font12.h"
#include "scene/Talk.h"
#include "scene/Where.h"

#include <cstddef>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

namespace
{

using dl::day::Day;
using dl::day::Moment;
using dl::talk::Talks;

constexpr char kPeople[] = "data/people.tsv";
constexpr char kTalk[] = "data/talk.tsv";

constexpr char kSomePeople[] = "# who\nnagi\tNagi\nsuzu\tSuzu\ngou\tGou\n";

void TestPeople()
{
    Talks t;
    std::string error;
    CHECK(t.ParsePeople(kSomePeople, error) && t.People().size() == 3);
    CHECK(t.FindPerson("suzu") != nullptr && t.FindPerson("suzu")->shown == "Suzu" && t.FindPerson("teru") == nullptr);
    CHECK(!t.ParsePeople("nagi\tNagi\nnagi\tNagi\n", error) && error == "line 2: this name has a row already");
    CHECK(t.People().empty()); // nothing kept
    CHECK(!t.ParsePeople("old man\tOld\n", error) && error.find("line 1:") == 0); // not a name
    CHECK(!t.ParsePeople("Nagi\tNagi\n", error) && error == "line 1: a person's name is in small letters");
    CHECK(!t.ParsePeople("nagi\n", error) && !t.ParsePeople("nagi\t\n", error));
}

/// The columns of a row: entry, person, moment, when, then, speaker, face, line.
std::string Row(const char* id, const char* person, const char* moment, const char* when, const char* then,
                const char* speaker, const char* face, const char* line)
{
    return std::string(id) + "\t" + person + "\t" + moment + "\t" + when + "\t" + then + "\t" + speaker + "\t" + face +
           "\t" + line + "\n";
}

/// The id of a picked entry, "(none)" for none: a check reads it without a null pointer to follow.
std::string IdOf(const dl::talk::Entry* entry)
{
    return entry != nullptr ? entry->id : "(none)";
}

std::string Some()
{
    return "# a few talks\n" + Row("hello", "suzu", "*", "first", "set:met_suzu", "nagi", "", "hello") +
           Row("hello", "", "", "", "", "suzu", "smile", "welcome back") +
           Row("again", "suzu", "evening", "talked:noon !flag:sung", "learn:practice", "suzu", "sorrow", "still") +
           Row("singer", "suzu", "*", "photo:N3", "", "suzu", "surprise", "me?") +
           Row("what", "suzu", "*", "photo", "", "suzu", "", "so what?") +
           Row("busy", "gou", "noon", "", "learn:storm", "gou", "neutral", "busy") +
           Row("told", "gou", "evening", "knows:storm flag:aerial", "", "gou", "", "I see");
}

void TestParse()
{
    Talks t;
    std::string error;
    CHECK(t.ParsePeople(kSomePeople, error));
    CHECK(t.Parse(Some(), error));
    CHECK(t.Entries().size() == 6);
    if (t.Entries().size() != 6)
    {
        return; // the reads below would run past the table
    }
    const dl::talk::Entry& hello = t.Entries()[0];
    CHECK(hello.id == "hello" && hello.person == "suzu" && hello.anyMoment && hello.lines.size() == 2);
    CHECK(hello.lines[1].speaker == "suzu" && hello.lines[1].face == dl::talk::Face::Smile && hello.row == 2);
    CHECK(hello.then.size() == 1 && hello.then[0].kind == dl::talk::Effect::Kind::Set && hello.then[0].name == "met_suzu");
    const dl::talk::Entry& again = t.Entries()[1];
    CHECK(!again.anyMoment && again.moment == Moment::Evening && again.when.size() == 2);
    CHECK(again.when[0].kind == dl::talk::Condition::Kind::Talked && again.when[0].moment == Moment::Noon);
    CHECK(again.when[1].kind == dl::talk::Condition::Kind::Flag && again.when[1].negated && again.when[1].name == "sung");
    CHECK(again.then[0].kind == dl::talk::Effect::Kind::Learn);
    // Windows line ends read
    std::string crlf = Row("busy", "gou", "noon", "", "", "gou", "", "busy");
    crlf.insert(crlf.size() - 1, "\r");
    CHECK(t.Parse(crlf, error) && t.Entries().size() == 1 && t.Entries()[0].lines[0].text == "busy");
    // each fault, refused with its line (the faulty row is line 2, after a good one), nothing kept
    const std::string good = Row("busy", "gou", "noon", "", "", "gou", "", "busy");
    const std::string faults[] = {
        "a\tgou\tnoon\t\t\tgou\t\n",                                       // seven columns
        Row("a", "teru", "noon", "", "", "gou", "", "x"),                  // no such person
        Row("a", "gou", "noon", "", "", "katsu", "", "x"),                 // no such speaker
        Row("a", "gou", "dawn", "", "", "gou", "", "x"),                   // no such moment
        Row("a", "gou", "noon", "photo:N9", "", "gou", "", "x"),           // not a photo of the box
        Row("a", "gou", "noon", "!first", "", "gou", "", "x"),             // first has no "not"
        Row("a", "gou", "noon", "talked:dawn", "", "gou", "", "x"),        // no such moment
        Row("a", "gou", "noon", "flag:", "", "gou", "", "x"),              // no name
        Row("a", "gou", "noon", "", "give:x", "gou", "", "x"),             // no such effect
        Row("a", "gou", "noon", "", "", "gou", "angry", "x"),              // no such face
        Row("a", "gou", "noon", "", "", "gou", "", ""),                    // an empty line
        Row("busy", "", "", "flag:aerial", "", "gou", "", "x"),            // the entry's column on a later row
        Row("", "gou", "noon", "", "", "gou", "", "x"),                    // no id
        Row("a", "gou", "noon", "knows:storm", "", "gou", "", "x"),        // a fact no entry teaches
        Row("a", "gou", "noon", "found:", "", "gou", "", "x"),             // no name
    };
    for (const std::string& f : faults)
    {
        CHECK(t.Parse(good, error) && t.Entries().size() == 1);
        CHECK(!t.Parse(good + f, error) && error.find("line 2:") == 0 && t.Entries().empty());
    }
    // an id used again apart from its rows
    CHECK(!t.Parse(good + Row("x", "gou", "noon", "", "", "gou", "", "y") + good, error) && error.find("line 3:") == 0);
}

/// Every face of a line has an expression of the model but the neutral one.
void TestExpressions()
{
    using dl::talk::Face;
    CHECK(dl::talk::ExpressionOf(Face::Neutral, false).name[0] == '\0');
    for (const Face face : {Face::Smile, Face::Surprise, Face::Sorrow})
    {
        const dl::talk::Expression quiet = dl::talk::ExpressionOf(face, false);
        const dl::talk::Expression open = dl::talk::ExpressionOf(face, true);
        CHECK(quiet.name[0] != '\0' && open.name[0] != '\0' && quiet.weight > 0.0f && quiet.weight <= open.weight && open.weight <= 1.0f);
    }
}

void TestPick()
{
    Talks t;
    std::string error;
    CHECK(t.ParsePeople(kSomePeople, error) && t.Parse(Some(), error));
    Day day;
    // the first meeting, in any moment
    const dl::talk::Entry* e = t.Pick("suzu", day, Moment::Noon, "");
    CHECK(IdOf(e) == "hello");
    if (e != nullptr)
    {
        dl::talk::Apply(*e, day, Moment::Noon);
    }
    CHECK(day.Has("met_suzu") && day.Talked("suzu", Moment::Noon));
    // met (Apply noted the talk): no first entry; at noon nothing else holds without a photo
    CHECK(t.Pick("suzu", day, Moment::Noon, "") == nullptr);
    // the photo shown: that one before any
    CHECK(IdOf(t.Pick("suzu", day, Moment::Noon, "N3")) == "singer");
    CHECK(IdOf(t.Pick("suzu", day, Moment::Noon, "N1")) == "what");
    // the evening, after a talk at noon and while the flag is not set
    e = t.Pick("suzu", day, Moment::Evening, "");
    CHECK(IdOf(e) == "again");
    if (e != nullptr)
    {
        dl::talk::Apply(*e, day, Moment::Evening);
    }
    CHECK(day.Knows("practice"));
    day.Set("sung");
    CHECK(t.Pick("suzu", day, Moment::Evening, "") == nullptr); // "not" the flag
    // talked:noon asks for a talk at noon: met in the evening only, it does not hold
    Day evening;
    evening.Talk("suzu", Moment::Evening);
    CHECK(t.Pick("suzu", evening, Moment::Evening, "") == nullptr);
    // a moment of its own; flags and facts together
    CHECK(IdOf(t.Pick("gou", day, Moment::Noon, "")) == "busy");
    CHECK(t.Pick("gou", day, Moment::Evening, "") == nullptr);
    day.Set("aerial");
    CHECK(t.Pick("gou", day, Moment::Evening, "") == nullptr); // the fact still unknown
    day.Learn("storm");
    CHECK(IdOf(t.Pick("gou", day, Moment::Evening, "")) == "told");
    CHECK(t.Pick("teru", day, Moment::Night, "") == nullptr); // no entries
}

/// NeverSet on a table of its own: a flag a talk waits on is reported unless a talk or the list given sets it.
void TestNeverSet()
{
    Talks t;
    std::string error;
    CHECK(t.ParsePeople(kSomePeople, error));
    const std::string table = Row("sets", "gou", "*", "", "set:sung", "gou", "", "x") +
                              Row("waits", "gou", "*", "flag:sung flag:aerial !flag:storm", "", "gou", "", "y") +
                              Row("again", "suzu", "*", "flag:storm", "", "suzu", "", "z");
    CHECK(t.Parse(table, error));
    // sung is set by a talk, aerial by the list; storm by neither, reported once though two entries read it
    const std::vector<std::string> never = t.NeverSet({"aerial"});
    CHECK(never.size() == 1 && never[0] == "storm");
    CHECK(t.NeverSet({}).size() == 2); // aerial too, without the list
}

void TestEveryone()
{
    Talks t;
    std::string error;
    CHECK(t.ParsePeople(std::string(kSomePeople) + "sora\tSora\n", error)); // the secret is kept from her
    const std::string table = Row("secret", "*", "*", "first", "", "nagi", "", "keep it") +
                              Row("secret", "", "", "", "", "*", "smile", "I will") +
                              Row("busy", "gou", "*", "", "", "gou", "", "busy");
    CHECK(t.Parse(table, error) && t.Entries().size() == 3); // the secret once for suzu and once for gou, then busy
    // in the file's place, before busy; never with Nagi herself, nor with Sora
    const std::string order[] = {"suzu", "gou", "gou"};
    for (std::size_t i = 0; i < t.Entries().size() && i < 3; ++i)
    {
        CHECK(t.Entries()[i].person == order[i]);
    }
    const bool copied = t.Entries().size() == 3 && t.Entries()[1].lines.size() == 2;
    CHECK(copied && t.Entries()[1].id == "secret" && t.Entries()[1].lines[0].speaker == "nagi" &&
          t.Entries()[1].lines[1].speaker == "gou" && t.Entries()[1].row == 1);
    // the first meeting with each says the secret; after it, the person's own talk
    Day day;
    const dl::talk::Entry* e = t.Pick("gou", day, Moment::Noon, "");
    CHECK(IdOf(e) == "secret" && e->person == "gou");
    if (e != nullptr)
    {
        dl::talk::Apply(*e, day, Moment::Noon);
    }
    e = t.Pick("gou", day, Moment::Noon, "");
    CHECK(IdOf(e) == "busy");
    e = t.Pick("suzu", day, Moment::Evening, "");
    CHECK(IdOf(e) == "secret" && e->person == "suzu");
    CHECK(t.Pick("sora", day, Moment::Noon, "") == nullptr); // her first meeting says no secret
    // * as the speaker belongs to an entry for every person only
    CHECK(!t.Parse(Row("busy", "gou", "*", "", "", "*", "", "busy"), error) && error.find("line 1:") == 0);
}

const std::string kFolder = "build/tests/talk_load"; ///< the files of TestLoad, removed at its end

/// `text` written as the file at `path`.
void WriteText(const std::string& path, const std::string& text)
{
    std::ofstream file(path, std::ios::binary);
    file << text;
}

void TestLoad()
{
    std::filesystem::remove_all(kFolder); // what a stopped run may have left
    std::filesystem::create_directories(kFolder);
    const std::string people = kFolder + "/people.tsv";
    const std::string talk = kFolder + "/talk.tsv";
    WriteText(people, kSomePeople);
    WriteText(talk, Some());
    Talks t;
    std::string error;
    CHECK(t.Load(people.c_str(), talk.c_str(), error) && t.People().size() == 3 && t.Entries().size() == 6);
    // a reload: the people file good (one person more), the talk file broken. The tables before stay whole.
    WriteText(people, std::string(kSomePeople) + "teru\tTeru\n");
    WriteText(talk, Some() + Row("a", "gou", "dawn", "", "", "gou", "", "x"));
    CHECK(!t.Load(people.c_str(), talk.c_str(), error) && error.find("line ") == 0);
    CHECK(t.People().size() == 3 && t.FindPerson("teru") == nullptr && t.Entries().size() == 6);
    // a file that cannot be opened changes nothing either
    CHECK(!t.Load(people.c_str(), (kFolder + "/none.tsv").c_str(), error));
    CHECK(t.People().size() == 3 && t.Entries().size() == 6);
    // a file with a UTF-8 byte-order mark in front (Notepad may write one) reads as the same file without it
    WriteText(people, std::string("\xEF\xBB\xBF") + kSomePeople);
    WriteText(talk, Some());
    std::string text;
    CHECK(dl::tsv::ReadFile(people.c_str(), text, error) && text == kSomePeople);
    Talks marked;
    CHECK(marked.Load(people.c_str(), talk.c_str(), error) && marked.People().size() == 3);
    std::filesystem::remove_all(kFolder);
}

void TestData()
{
    Talks t;
    std::string error;
    CHECK(t.Load(kPeople, kTalk, error));
    if (!error.empty())
    {
        std::printf("  %s\n", error.c_str());
    }
    CHECK(!t.Entries().empty() && t.FindPerson("nagi") != nullptr);
    for (const std::string& flag : t.NeverSet(dl::day::Threads()))
    {
        std::printf("  a talk waits on the flag %s, which nothing sets\n", flag.c_str());
        CHECK(false);
    }
    // the secret at the first meeting with each person but Nagi and Sora, at noon and in the evening; never at night
    for (const dl::talk::Person& p : t.People())
    {
        const bool keeps = p.name != dl::talk::kPlayer && p.name != "sora";
        const std::string noon = p.name == "teru" ? "back.teru" : p.name == "kochi" ? "storm.noon" : "secret.noon"; // two have an entry of their own
        const std::string dusk = p.name == "teru" ? "dusk.teru" : p.name == "kochi" ? "storm.dusk" : "secret.evening";
        CHECK((IdOf(t.Pick(p.name, Day(), Moment::Noon, "")) == noon) == keeps);
        CHECK((IdOf(t.Pick(p.name, Day(), Moment::Evening, "")) == dusk) == keeps);
        CHECK(IdOf(t.Pick(p.name, Day(), Moment::Night, "")).rfind("secret", 0) != 0);
    }
    // in full once: one close to her greets her in their own words, and goes on with their own talk; the others have heard of it
    Day second;
    dl::talk::Apply(*t.Pick("suzu", second, Moment::Noon, ""), second, Moment::Noon);
    const dl::talk::Entry* shorter = t.Pick("gou", second, Moment::Noon, "");
    CHECK(second.Has("secret_told") && IdOf(shorter) == "short.gou.noon" && shorter->lines.size() == 2);
    CHECK(IdOf(t.Pick("gou", second, Moment::Evening, "")) == "short.gou.evening");
    second.Set("aerial"); // Kochi is told of the storm only while nothing has been done about it
    CHECK(IdOf(t.Pick("kochi", second, Moment::Evening, "")) == "short.kochi.evening");
    CHECK(IdOf(t.Pick("crowd_c", second, Moment::Noon, "")) == "day.crowd_c");
    // a second talk in the same moment has a word of its own; what a first meeting goes on into is no second talk, and a clue stays before it
    second.Talk("crowd_c", Moment::Noon);
    CHECK(IdOf(t.Pick("crowd_c", second, Moment::Noon, "")) == "again.crowd_c.noon" && IdOf(t.Pick("crowd_c", second, Moment::Noon, "", true)) == "day.crowd_c");
    CHECK(IdOf(t.Pick("crowd_c", second, Moment::Evening, "")) == "dusk.crowd_c");
    second.Talk("gou", Moment::Noon);
    CHECK(IdOf(t.Pick("gou", second, Moment::Noon, "")) == "crack.gou");
    second.Learn("gou_timber");
    CHECK(IdOf(t.Pick("gou", second, Moment::Noon, "")) == "again.gou.noon");
    // a person first met at night has met Nagi: the first noon after is no first meeting, and says no secret
    Day night;
    night.Talk("gou", Moment::Night);
    CHECK(IdOf(t.Pick("gou", night, Moment::Noon, "")) == "crack.gou");
    // but for her father, who greets her in the night and once more by day, where he sees her for the first time
    CHECK(IdOf(t.Pick("teru", night, Moment::Night, "")) == "night.teru");
    night.Talk("teru", Moment::Night);
    CHECK(IdOf(t.Pick("teru", night, Moment::Noon, "")) == "back.teru" && IdOf(t.Pick("teru", night, Moment::Evening, "")) == "dusk.teru");
    night.Talk("teru", Moment::Noon);
    CHECK(IdOf(t.Pick("teru", night, Moment::Noon, "")) == "again.teru.noon");
    // in the evening after a talk at noon, a photo shown is answered before the remembered words are said
    Day day;
    day.Talk("suzu", Moment::Noon);
    CHECK(IdOf(t.Pick("suzu", day, Moment::Evening, "N1")) == "photo.other");
    CHECK(IdOf(t.Pick("suzu", day, Moment::Evening, "")) == "remember.suzu");
    // the sea watch (DESIGN 8.9): the dress alone gets the question; with the letters read Suzu says what she wants, and the photo of the
    // sea from the church gives it to her. Shown before, the same photo is only a view
    CHECK(IdOf(t.Pick("suzu", day, Moment::Noon, "E1")) == "dress.shown" && IdOf(t.Pick("suzu", day, Moment::Noon, "N1")) == "photo.other");
    CHECK(IdOf(t.Pick("suzu", day, Moment::Noon, "N6")) == "square.shown");
    CHECK(day.Learn("suzu_letters"));
    const dl::talk::Entry* heart = t.Pick("suzu", day, Moment::Noon, "E1");
    CHECK(IdOf(heart) == "dress.heart" && IdOf(t.Pick("suzu", day, Moment::Noon, "", true)) == "practice.suzu" && IdOf(t.Pick("suzu", day, Moment::Noon, "")) == "again.suzu.noon");
    if (heart != nullptr)
    {
        dl::talk::Apply(*heart, day, Moment::Noon);
    }
    CHECK(!day.Has("sea_watch") && day.Knows("suzu_sea") && IdOf(t.Pick("suzu", day, Moment::Noon, "")) == "wish.suzu");
    CHECK(IdOf(t.Pick("suzu", day, Moment::Noon, "E1")) == "dress.again" && IdOf(t.Pick("suzu", day, Moment::Noon, "N4")) == "nosea.shown");
    const dl::talk::Entry* square = t.Pick("suzu", day, Moment::Noon, "N6");
    CHECK(IdOf(square) == "square.heart");
    if (square != nullptr)
    {
        dl::talk::Apply(*square, day, Moment::Noon);
    }
    CHECK(day.Has("sea_watch") && IdOf(t.Pick("suzu", day, Moment::Noon, "")) == "church.suzu");
    int boxes = 0;
    const auto glyphs = [&boxes](const std::string& text)
    {
        for (const char* p = text.c_str(); *p != 0;)
        {
            const char32_t c = dl::font12::Next(p);
            if (&dl::font12::Find(c) == &dl::font12::kBox)
            {
                std::printf("  no glyph for U+%04X in: %s\n", static_cast<unsigned>(c), text.c_str());
                ++boxes;
            }
        }
    };
    for (const dl::talk::Person& p : t.People())
    {
        glyphs(p.shown);
    }
    for (const dl::talk::Entry& e : t.Entries())
    {
        for (const dl::talk::Line& line : e.lines)
        {
            glyphs(line.text);
        }
    }
    CHECK(boxes == 0); // python tools/font/bake.py
}

/// Where Sora is: when it is asked, and that each of the ten photos is answered, one of them with the place (scene/Where.h).
void TestWhere()
{
    dl::day::Day day;
    for (const char* flag : {"aerial", "sea_watch", "stair"})
    {
        CHECK(!dl::where::MayAsk(day, Moment::Night, 0) && day.Set(flag));
    }
    CHECK(dl::where::MayAsk(day, Moment::Night, 0) && !dl::where::MayAsk(day, Moment::Evening, 0) && !dl::where::MayAsk(day, Moment::Night, 1));
    CHECK(day.Learn("spare_key") && !dl::where::MayAsk(day, Moment::Night, 2));
    CHECK(day.Learn("teru_studio") && dl::where::MayAsk(day, Moment::Night, 2));

    dl::talk::Talks t;
    std::string error;
    CHECK(t.Load("data/people.tsv", "data/talk.tsv", error) && t.Named(dl::where::kAsk) != nullptr);
    for (const std::string& photo : dl::day::Photos())
    {
        const dl::talk::Entry* e = t.Answer(dl::talk::kPlayer, day, Moment::Night, photo);
        CHECK(IdOf(e) == "where." + photo);
        dl::day::Day after = day;
        if (e != nullptr)
        {
            dl::talk::Apply(*e, after, Moment::Night);
        }
        CHECK(dl::where::MayAsk(after, Moment::Night, 2) == (photo != "E4")); // the right one ends the question
    }
}

} // namespace

int main()
{
    TestPeople();
    TestParse();
    TestExpressions();
    TestPick();
    TestNeverSet();
    TestEveryone();
    TestLoad();
    TestData();
    TestWhere();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
