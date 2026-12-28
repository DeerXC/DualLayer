// Talk.h - what the people say (docs/DESIGN.md 3.11): the people of data/people.tsv and the talks of data/talk.tsv,
// read and checked. When Nagi talks to someone, the first of that person's entries whose conditions hold is said; the
// conditions ask only the Day (scene/Day.h), the moment and the photo shown, and Apply notes the talk on the Day.
// People:  a row is a name (the one the talks use, small letters) and, after one tab, the name shown above a line.
// Talks:   a row is one line said, eight columns split by tabs:
//            entry   an id of the entry the line belongs to; the rows of an entry stand together, in the order said
//            person  whom the talk is with (a name of the people), or * for every person but Nagi and Sora: the
//                    entry stands once for each of them, in its place of the file (the secret of each first meeting,
//                    kept from Sora, DESIGN 3.11)
//            moment  night, noon, evening, or * for any
//            when    its conditions, all of which must hold, split by spaces (empty: always):
//                      first        the first meeting with the person (no talk with them in any moment yet)
//                      again        a talk with them in this moment before: the word for whoever comes back
//                      talked:M     a talk with them in moment M before (remembered words)
//                      photo        a photo is shown, whichever; photo:N3 that one (DESIGN 3.13)
//                      flag:NAME    a flag of the Day (word passed on, belief)
//                      knows:NAME   a known fact, one that an entry of the file teaches (learn:NAME)
//                      found:NAME   a fact she found herself, a row of data/clues.tsv (tests/test_clues.cpp checks it)
//                    with ! before talked, flag, knows or found for "not"
//            then    what is done when it ends, split by spaces: set:NAME (a flag), learn:NAME (a known fact)
//            speaker who says this line (a name of the people; nagi is the player); in an entry for every person, *
//                    is the person the talk is with
//            face    the portrait's expression: neutral (or empty), smile, surprise, sorrow
//            line    the text, as shown
//          person, moment, when and then are given on an entry's first row only and left empty on the rest. A line
//          that starts with # is a comment. A fault is refused with its line number, and nothing of the file is kept.
// Plain C++, no Windows: tested without a window (tests/test_talk.cpp).
#pragma once

#include "scene/Day.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cstddef>
#include <string>
#include <vector>

namespace dl::talk
{

enum class Face
{
    Neutral,
    Smile,
    Surprise,
    Sorrow,
};

/// One condition of an entry (the column `when`).
struct Condition
{
    enum class Kind
    {
        First,    ///< the first meeting with the person
        Talked,   ///< a talk with the person in `moment` before
        Again,    ///< a talk with the person in the moment of now before, one that has ended: not the first meeting that goes on into this
        AnyPhoto, ///< a photo is shown, whichever
        Photo,    ///< this photo is shown
        Flag,     ///< this flag is set
        Knows,    ///< this fact is known, one that a talk teaches
        Found,    ///< this fact is known, one that a clue shows (scene/Clues.h)
    };
    Kind kind = Kind::First;
    bool negated = false;                   ///< "!": not talked, the flag not set, the fact not known
    std::string name;                       ///< the photo, the flag or the fact
    day::Moment moment = day::Moment::Noon; ///< Talked's moment
};

/// One effect of an entry (the column `then`).
struct Effect
{
    enum class Kind
    {
        Set,   ///< sets a flag
        Learn, ///< adds a known fact
    };
    Kind kind = Kind::Set;
    std::string name;
};

struct Line
{
    std::string speaker; ///< a name of the people
    Face face = Face::Neutral;
    std::string text;
};

struct Entry
{
    std::string id;
    std::string person;
    bool anyMoment = true;                  ///< "*": said in every moment
    day::Moment moment = day::Moment::Noon; ///< else only in this one
    std::vector<Condition> when;
    std::vector<Effect> then;
    std::vector<Line> lines;
    int row = 0; ///< the line of the file its first row is on, for messages
};

/// The player: she talks with the people, so an entry for every person (person *) is not said with her.
inline constexpr char kPlayer[] = "nagi";

/// Sora: the secret is kept from her (DESIGN 3.11), so an entry for every person is not said with her either.
inline constexpr char kKeptFrom[] = "sora";
/// An entry whose id begins so is begun by its name (Talks::Named) and never picked by who is near.
inline constexpr char kNamedOnly[] = "opening.";
/// An answer through a door (scene/Homes.h): nobody was met.
inline constexpr char kThroughDoor[] = "home.";

/// The word of the columns person and speaker for every person but the player and Sora.
inline constexpr char kEveryone[] = "*";

struct Person
{
    std::string name;  ///< as the talks name it: "suzu"
    std::string shown; ///< as the screen shows it above a line: "スズ"
    float pace = 1.0f; ///< how fast they speak, of the common speed ([talk] letters_per_second)
};

/// The words of a face ("neutral" or empty, "smile", "surprise", "sorrow") into `out`; false for anything else.
inline bool ParseFace(const std::string& text, Face& out)
{
    const struct
    {
        const char* word;
        Face face;
    } words[] = {{"", Face::Neutral},
                 {"neutral", Face::Neutral},
                 {"smile", Face::Smile},
                 {"surprise", Face::Surprise},
                 {"sorrow", Face::Sorrow}};
    for (const auto& w : words)
    {
        if (text == w.word)
        {
            out = w.face;
            return true;
        }
    }
    return false;
}

/// The expression of the model that shows a face, by its name in VRM 1.0, and how much of it.
struct Expression
{
    const char* name;
    float weight;
};

/// `open`: of one who shows everything, as Sora does; else of one who shows little. The portraits have the same faces
/// (data/character/portraits.toml). WHY "relaxed" for a quiet smile: "happy" half shuts the eyes at half its weight. TUNE: 0.4 .. 1
inline Expression ExpressionOf(Face face, bool open)
{
    switch (face)
    {
    case Face::Smile:
        return open ? Expression{"happy", 1.0f} : Expression{"relaxed", 1.0f};
    case Face::Surprise:
        return {"surprised", open ? 0.8f : 0.6f};
    case Face::Sorrow:
        return {"sad", open ? 1.0f : 0.8f};
    default:
        return {"", 0.0f};
    }
}

/// Whether every condition of `entry` holds for a talk in `moment` with `photo` shown ("" for none) as `day` stands.
/// `goesOn`: the person goes on by themselves from a first meeting, so what they have to say is not said a second time.
inline bool Holds(const Entry& entry, const day::Day& day, day::Moment moment, const std::string& photo, bool goesOn = false)
{
    if (!entry.anyMoment && entry.moment != moment)
    {
        return false;
    }
    for (const Condition& c : entry.when)
    {
        bool yes = false;
        switch (c.kind)
        {
        case Condition::Kind::First:
            yes = !day.Met(entry.person);
            break;
        case Condition::Kind::Talked:
            yes = day.Talked(entry.person, c.moment);
            break;
        case Condition::Kind::Again:
            yes = !goesOn && day.Talked(entry.person, moment);
            break;
        case Condition::Kind::AnyPhoto:
            yes = !photo.empty();
            break;
        case Condition::Kind::Photo:
            yes = photo == c.name;
            break;
        case Condition::Kind::Flag:
            yes = day.Has(c.name);
            break;
        case Condition::Kind::Knows:
        case Condition::Kind::Found:
            yes = day.Knows(c.name);
            break;
        }
        if (yes == c.negated)
        {
            return false;
        }
    }
    return true;
}

/// What an entry does when it ends, said in `moment`: the talk with its person noted (so `first` and `talked:M` ask
/// of it after) and its flags set and its facts learned on `day`.
inline void Apply(const Entry& entry, day::Day& day, day::Moment moment)
{
    day.Talk(entry.person, moment);
    for (const Effect& e : entry.then)
    {
        if (e.kind == Effect::Kind::Set)
        {
            day.Set(e.name);
        }
        else
        {
            day.Learn(e.name);
        }
    }
}

class Talks
{
  public:
    /// The people, from the text of data/people.tsv. On a fault: false, `error` names the line, and none are kept.
    bool ParsePeople(const std::string& table, std::string& error)
    {
        m_people.clear();
        std::vector<Person> people;
        const bool ok = tsv::EachRow(table,
                                [&](const std::vector<std::string>& cells, int number)
                                {
                                    if (cells.size() < 2 || cells.size() > 3 || !day::IsName(cells[0]) || cells[1].empty())
                                    {
                                        return tsv::Fail(error, number, "a person is a name, the name shown and, where it is not 1, the pace, split by tabs");
                                    }
                                    for (char c : cells[0])
                                    {
                                        if (c >= 'A' && c <= 'Z')
                                        {
                                            return tsv::Fail(error, number, "a person's name is in small letters");
                                        }
                                    }
                                    for (const Person& p : people)
                                    {
                                        if (p.name == cells[0])
                                        {
                                            return tsv::Fail(error, number, "this name has a row already");
                                        }
                                    }
                                    float pace = 1.0f;
                                    if (cells.size() == 3 && (!tsv::Numbers(cells[2], 1, &pace) || pace < 0.5f || pace > 2.0f))
                                    {
                                        return tsv::Fail(error, number, "a pace is 0.5 .. 2");
                                    }
                                    people.push_back({cells[0], cells[1], pace});
                                    return true;
                                });
        if (ok)
        {
            m_people = std::move(people);
        }
        return ok;
    }

    /// The talks, from the text of data/talk.tsv, every name checked against the people read before. On a fault:
    /// false, `error` names the line, and none are kept.
    bool Parse(const std::string& table, std::string& error)
    {
        m_entries.clear();
        std::vector<Entry> entries;
        bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                          { return AddRow(entries, cells, number, error); });
        if (ok)
        {
            entries = ForEveryone(entries);
            ok = CheckKnows(entries, error);
        }
        if (ok)
        {
            m_entries = std::move(entries);
        }
        return ok;
    }

    /// Both files: the people at `peoplePath`, then the talks at `talkPath`. They are read into new tables, kept only
    /// when both files read: on a fault (an F5 reload with a broken file) the tables before stay as they were, so the
    /// people and the talks never come from two different loads.
    bool Load(const char* peoplePath, const char* talkPath, std::string& error)
    {
        Talks loaded;
        std::string text;
        if (!tsv::ReadFile(peoplePath, text, error) || !loaded.ParsePeople(text, error) ||
            !tsv::ReadFile(talkPath, text, error) || !loaded.Parse(text, error))
        {
            return false;
        }
        *this = std::move(loaded);
        return true;
    }

    /// The first entry with `person` whose conditions hold (Holds); nullptr when none does.
    const Entry* Pick(const std::string& person, const day::Day& day, day::Moment moment,
                      const std::string& photo, bool goesOn = false) const
    {
        for (const Entry& e : m_entries)
        {
            if (e.person == person && e.id.rfind(kNamedOnly, 0) != 0 && Holds(e, day, moment, photo, goesOn))
            {
                return &e;
            }
        }
        return nullptr;
    }

    /// The entry with the id `id`; nullptr when there is none.
    const Entry* Named(const std::string& id) const
    {
        for (const Entry& e : m_entries)
        {
            if (e.id == id)
            {
                return &e;
            }
        }
        return nullptr;
    }

    /// What `person` says to `photo` when it is shown to them: the first entry that asks for a photo and whose conditions hold;
    /// nullptr when none does. The entries without such a condition are what they say by themselves (Pick).
    const Entry* Answer(const std::string& person, const day::Day& day, day::Moment moment, const std::string& photo) const
    {
        for (const Entry& e : m_entries)
        {
            const bool asks = std::any_of(e.when.begin(), e.when.end(), [](const Condition& c)
                                          { return c.kind == Condition::Kind::AnyPhoto || c.kind == Condition::Kind::Photo; });
            if (asks && e.person == person && Holds(e, day, moment, photo))
            {
                return &e;
            }
        }
        return nullptr;
    }

    /// The person named `name`; nullptr when there is none.
    const Person* FindPerson(const std::string& name) const
    {
        for (const Person& p : m_people)
        {
            if (p.name == name)
            {
                return &p;
            }
        }
        return nullptr;
    }

    /// Whether an entry teaches the fact `name` (learn:NAME).
    bool Teaches(const std::string& name) const
    {
        return Teaches(m_entries, name);
    }

    /// The flags the conditions read that no entry sets and that are not in `setElsewhere` (the threads' flags,
    /// day::Threads): a talk that waits on one of them is never said. For the test of the shipped data.
    std::vector<std::string> NeverSet(const std::vector<std::string>& setElsewhere) const
    {
        std::vector<std::string> out;
        for (const Entry& e : m_entries)
        {
            for (const Condition& c : e.when)
            {
                if (c.kind == Condition::Kind::Flag && !Sets(c.name) && !Contains(setElsewhere, c.name) &&
                    !Contains(out, c.name))
                {
                    out.push_back(c.name);
                }
            }
        }
        return out;
    }

    const std::vector<Entry>& Entries() const
    {
        return m_entries;
    }

    const std::vector<Person>& People() const
    {
        return m_people;
    }

  private:
    static bool Contains(const std::vector<std::string>& list, const std::string& name)
    {
        for (const std::string& n : list)
        {
            if (n == name)
            {
                return true;
            }
        }
        return false;
    }

    /// Whether an entry's effects set the flag `name`.
    bool Sets(const std::string& name) const
    {
        for (const Entry& e : m_entries)
        {
            for (const Effect& f : e.then)
            {
                if (f.kind == Effect::Kind::Set && f.name == name)
                {
                    return true;
                }
            }
        }
        return false;
    }

    /// `entries` with each entry for every person (person *) written out once for each person but the player and
    /// Sora, in its place, its speaker * made that person. The copies keep the entry's id and row.
    std::vector<Entry> ForEveryone(const std::vector<Entry>& entries) const
    {
        std::vector<Entry> out;
        for (const Entry& e : entries)
        {
            if (e.person != kEveryone)
            {
                out.push_back(e);
                continue;
            }
            for (const Person& p : m_people)
            {
                if (p.name == kPlayer || p.name == kKeptFrom)
                {
                    continue;
                }
                Entry copy = e;
                copy.person = p.name;
                for (Line& line : copy.lines)
                {
                    if (line.speaker == kEveryone)
                    {
                        line.speaker = p.name;
                    }
                }
                out.push_back(copy);
            }
        }
        return out;
    }

    /// Whether an entry of `entries` teaches the fact `name` (learn:NAME).
    static bool Teaches(const std::vector<Entry>& entries, const std::string& name)
    {
        for (const Entry& e : entries)
        {
            for (const Effect& f : e.then)
            {
                if (f.kind == Effect::Kind::Learn && f.name == name)
                {
                    return true;
                }
            }
        }
        return false;
    }

    /// Every fact a condition asks for with knows:NAME is taught by an entry (one she finds herself is asked with found:), so
    /// a fact that none teaches is a misspelt name, and its talk would never be said (or, with !, always). False, with
    /// the line of the entry that asks, on the first that none teaches.
    static bool CheckKnows(const std::vector<Entry>& entries, std::string& error)
    {
        for (const Entry& e : entries)
        {
            for (const Condition& c : e.when)
            {
                if (c.kind == Condition::Kind::Knows && !Teaches(entries, c.name))
                {
                    return tsv::Fail(error, e.row, "no entry teaches the fact " + c.name + " (learn:" + c.name + ")");
                }
            }
        }
        return true;
    }

    /// The column `when` into `out`; false on a word that is no condition (or names no photo or moment).
    static bool ParseWhen(const std::string& text, std::vector<Condition>& out)
    {
        for (std::string w : tsv::Words(text))
        {
            Condition c;
            c.negated = w[0] == '!';
            if (c.negated)
            {
                w.erase(0, 1);
            }
            const std::size_t colon = w.find(':');
            const bool bare = colon == std::string::npos; // "first", "photo"
            const std::string kind = w.substr(0, colon);
            c.name = bare ? "" : w.substr(colon + 1);
            if (kind == "first" && bare && !c.negated)
            {
                c.kind = Condition::Kind::First;
            }
            else if (kind == "again" && bare && !c.negated)
            {
                c.kind = Condition::Kind::Again;
            }
            else if (kind == "talked" && !bare && day::MomentOf(c.name, c.moment))
            {
                c.kind = Condition::Kind::Talked;
            }
            else if (kind == "photo" && bare && !c.negated)
            {
                c.kind = Condition::Kind::AnyPhoto;
            }
            else if (kind == "photo" && !bare && !c.negated && Contains(day::Photos(), c.name))
            {
                c.kind = Condition::Kind::Photo;
            }
            else if (kind == "flag" && day::IsName(c.name))
            {
                c.kind = Condition::Kind::Flag;
            }
            else if (kind == "knows" && day::IsName(c.name))
            {
                c.kind = Condition::Kind::Knows;
            }
            else if (kind == "found" && day::IsName(c.name))
            {
                c.kind = Condition::Kind::Found;
            }
            else
            {
                return false;
            }
            out.push_back(c);
        }
        return true;
    }

    /// The column `then` into `out`; false on a word that is no effect.
    static bool ParseThen(const std::string& text, std::vector<Effect>& out)
    {
        for (const std::string& w : tsv::Words(text))
        {
            const std::size_t colon = w.find(':');
            if (colon == std::string::npos || !day::IsName(w.substr(colon + 1)))
            {
                return false;
            }
            const std::string kind = w.substr(0, colon);
            Effect e;
            e.name = w.substr(colon + 1);
            if (kind == "set")
            {
                e.kind = Effect::Kind::Set;
            }
            else if (kind == "learn")
            {
                e.kind = Effect::Kind::Learn;
            }
            else
            {
                return false;
            }
            out.push_back(e);
        }
        return true;
    }

    /// One row of data/talk.tsv: a new entry when its id differs from the entry before, else one more line of it.
    bool AddRow(std::vector<Entry>& entries, const std::vector<std::string>& cells, int number,
                std::string& error) const
    {
        enum Column
        {
            kId,
            kPerson,
            kMoment,
            kWhen,
            kThen,
            kSpeaker,
            kFace,
            kText,
            kColumns
        };
        if (cells.size() != kColumns)
        {
            return tsv::Fail(error, number, "a line of a talk has eight columns split by tabs");
        }
        if (cells[kId].empty())
        {
            return tsv::Fail(error, number, "the entry's id is empty");
        }
        const bool more = !entries.empty() && entries.back().id == cells[kId];
        if (!more)
        {
            for (const Entry& e : entries)
            {
                if (e.id == cells[kId])
                {
                    return tsv::Fail(error, number, "the entry " + cells[kId] + " is used before, apart from its rows");
                }
            }
            Entry e;
            e.id = cells[kId];
            e.row = number;
            e.person = cells[kPerson];
            if (e.person != kEveryone && FindPerson(e.person) == nullptr)
            {
                return tsv::Fail(error, number, "no person named \"" + e.person + "\" (data/people.tsv)");
            }
            e.anyMoment = cells[kMoment] == "*";
            if (!e.anyMoment && !day::MomentOf(cells[kMoment], e.moment))
            {
                return tsv::Fail(error, number, "a moment is night, noon, evening or *");
            }
            if (!ParseWhen(cells[kWhen], e.when))
            {
                return tsv::Fail(error, number,
                            "a condition is first, again, talked:MOMENT, photo, photo:ID (DESIGN 3.13), flag:NAME or "
                            "knows:NAME or found:NAME, with ! before talked, flag, knows or found");
            }
            if (!ParseThen(cells[kThen], e.then))
            {
                return tsv::Fail(error, number, "an effect is set:NAME or learn:NAME");
            }
            entries.push_back(e);
        }
        else if (!cells[kPerson].empty() || !cells[kMoment].empty() || !cells[kWhen].empty() ||
                 !cells[kThen].empty())
        {
            return tsv::Fail(error, number, "person, moment, when and then are given on an entry's first row only");
        }
        Line line;
        line.speaker = cells[kSpeaker];
        line.text = cells[kText];
        const bool theirs = line.speaker == kEveryone && entries.back().person == kEveryone; // the person met
        if (!theirs && FindPerson(line.speaker) == nullptr)
        {
            return tsv::Fail(error, number,
                             "no speaker named \"" + line.speaker +
                                 "\" (data/people.tsv; * only in an entry for every person)");
        }
        if (!ParseFace(cells[kFace], line.face))
        {
            return tsv::Fail(error, number, "a face is neutral, smile, surprise or sorrow");
        }
        if (line.text.empty())
        {
            return tsv::Fail(error, number, "the line is empty");
        }
        entries.back().lines.push_back(line);
        return true;
    }

    std::vector<Person> m_people;
    std::vector<Entry> m_entries;
};

} // namespace dl::talk
