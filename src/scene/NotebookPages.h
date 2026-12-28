// NotebookPages.h - what the four pages of Nagi's notebook hold (docs/DESIGN.md 4), worked out from a Day: the list of
// the lost, the album of the ten photos, what she knows, and the map (only named here: the map view draws it).
// List:    data/lost.tsv, one row a person: the group (where last seen), the flag that saves the person and the name.
//          The groups are written in the order of their first row, each with its names under it. A name whose flag is
//          set is saved: the first time the list is shown after that it is Fading (it fades before the player's
//          eyes), and after that Saved (not written; its place stays, as ink on paper does not move up).
// Album:   the ten photos of the tin box (scene/Day.h Photos), 5 by 2, each entered or not, with its back when the
//          map data gives one (SetBacks).
// Knows:   one known fact a line, in the order of data/facts.tsv (a fact with no row after them, by name); the line is
//          the row's text, or the mark ? while the author has not written it (kPlaceholder, the list's mark for a
//          gap: one mark for every line not written yet, and a glyph the overlay has). A fact keeps a pencil dot
//          until a sheet that holds it is passed to Seen (Shown, below).
// Added:   the lines added to the page of facts since it was last asked, each once: what the corner's notebook icon
//          shows the start of (DESIGN 4, about 3 s with the sound of a pencil; the icon is the game's).
// Sheets:  the facts run on over as many sheets as they need (render/NotebookPage.h counts them and turns them);
//          Show is told which sheet of the page is open.
// Shown:   Show(page) works out the page as it stands and keeps it (what Draw draws while the page is open), and then
//          notes the list as seen, so the same fading and dots are drawn until the page is shown again. The facts are
//          noted by Seen, with those the open sheet holds (render/NotebookPage.h OnSheet): a fact on a sheet not
//          turned to keeps its dot. The notebook opens
//          at the page last shown (Last). The record of what was seen is not part of a save: after a load, Settle
//          notes everything as seen, so nothing fades that was saved before.
// Plain C++, no Windows: tested without a window (tests/test_pages.cpp).
#pragma once

#include "core/Text.h"
#include "scene/Day.h"
#include "scene/Talk.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cstddef>
#include <map>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace dl::pages
{

enum class Page
{
    List,
    Album,
    Knows,
    Map,
};

constexpr int kPageCount = 4;

/// The flag of the day set when Nagi copies the names from the board at the church door (DESIGN 10.6).
inline constexpr char kCopied[] = "names_copied";

/// The title of a page and the word on its tab, in English (said through data/text_ja.tsv when drawn). Placeholders:
/// DESIGN 4 quotes only the list's heading, "lost that night"; the other words are its names for the pages.
inline const char* Title(Page page)
{
    return page == Page::List    ? "lost that night"
           : page == Page::Album ? "the album"
           : page == Page::Knows ? "what she knows"
                                 : "the map";
}

inline const char* TabWord(Page page)
{
    return page == Page::List ? "list" : page == Page::Album ? "album" : page == Page::Knows ? "knows" : "map";
}

/// The mark of a placeholder: a cell of data/lost.tsv the author has not written yet, and a fact with no line.
inline constexpr char kPlaceholder = '?';

/// Before the name of a question among the facts: no fact begins so.
inline const std::string kAsks = "?";

/// The headings of the page of what she knows, and the hours under the photos: rows of data/text_ja.tsv.
inline constexpr const char* kOpenHeading = "still open";
inline constexpr const char* kFactsHeading = "found out";
inline constexpr const char* kDoneHeading = "answered";
inline constexpr const char* kNoonWord = "at noon";
inline constexpr const char* kEveningWord = "in the evening";

/// The hour of photo `id`, "N1" .. "E4", in the language of the screen.
inline const char* HourWord(const std::string& id)
{
    return text::Say(!id.empty() && id[0] == 'N' ? kNoonWord : kEveningWord);
}

/// One person of data/lost.tsv.
struct Lost
{
    std::string group;  ///< where last seen, as written above the names
    std::string flag;   ///< the flag that saves the person (day::Threads)
    std::string person; ///< a name of data/people.tsv, or "?" while none is given
    std::string shown;  ///< the name as written: the person's shown name, or "?"
};

/// How a name of the list is written.
enum class Ink
{
    Lost,   ///< not saved: written
    Fading, ///< saved since the list was last shown: fades while the page is open
    Saved,  ///< saved before that: not written
};

/// A line of the list: a group's heading, or a name under it.
struct ListLine
{
    std::string text;
    bool heading = false;
    Ink ink = Ink::Lost; ///< of a name
};

/// One row of data/changed.tsv: a photo whose picture is another one from a flag on, and what Nagi notes of it.
struct PhotoChange
{
    std::string photo;
    std::string flag;
    std::string line;
};

/// One row of data/questions.tsv: what Nagi asks herself, from what opens it until what answers it, each a known fact or a flag.
struct Question
{
    std::string name;
    std::string opens;
    std::string answers;
    std::string line;
};

struct AlbumPhoto
{
    std::string id; ///< "N1" .. "E4"
    bool entered = false;
    std::string back;    ///< the line on its back; "" when the data gives none
    std::string picture; ///< its picture by the name the overlay has for it (photo::PictureName); "" when there is none yet
    std::string label;   ///< under the picture: its hour, and once it has been entered its place before that
};

struct FactLine
{
    std::string fact; ///< the name
    std::string text; ///< as written
    bool dot = false; ///< not yet shown on the page: a pencil dot
    bool struck = false; ///< a question that is answered: struck through
    bool heading = false; ///< a heading of the page (Sorted), no fact: its name is empty
    bool settled = false; ///< found out about a thread that is done: it stands with the answered questions, faint
};

/// A page as Show worked it out: only the part of its page is filled.
struct Shown
{
    Page page = Page::List;
    int sheet = 0; ///< the sheet of the page that is open (the facts run on over several), from 0
    std::vector<ListLine> list;
    std::vector<AlbumPhoto> album;
    std::vector<FactLine> facts;
};

class Pages
{
  public:
    /// The lost from the text of data/lost.tsv, every person checked against `people`. On a fault: false, `error`
    /// names the line, and none are kept.
    bool ParseLost(const std::string& table, const talk::Talks& people, std::string& error)
    {
        std::vector<Lost> lost;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return AddLost(lost, cells, number, people, error); });
        m_lost = ok ? lost : std::vector<Lost>();
        return ok;
    }

    /// The lines of the facts from the text of data/facts.tsv. On a fault: false, `error` names the line, and none
    /// are kept.
    bool ParseFacts(const std::string& table, std::string& error)
    {
        std::vector<std::pair<std::string, std::string>> facts;
        m_threads.clear();
        const bool ok = tsv::EachRow(table,
                                     [&](const std::vector<std::string>& cells, int number)
                                     {
                                         if (cells.size() < 2 || cells.size() > 3 || !day::IsName(cells[0]) || (cells.size() == 3 && !day::IsName(cells[2])))
                                         {
                                             return tsv::Fail(error, number, "a fact is a name, a tab and its line, and may have a tab and its thread");
                                         }
                                         for (const auto& f : facts)
                                         {
                                             if (f.first == cells[0])
                                             {
                                                 return tsv::Fail(error, number, "this fact has a row already");
                                             }
                                         }
                                         facts.push_back({cells[0], cells[1]});
                                         if (cells.size() == 3)
                                         {
                                             m_threads[cells[0]] = cells[2];
                                         }
                                         return true;
                                     });
        m_facts = ok ? facts : std::vector<std::pair<std::string, std::string>>();
        return ok;
    }

    /// The questions from the text of data/questions.tsv. On a fault: false, `error` names the line, and none are kept.
    bool ParseQuestions(const std::string& table, std::string& error)
    {
        m_questions.clear();
        std::vector<Question> questions;
        const bool ok = tsv::EachRow(table,
                                     [&](const std::vector<std::string>& cells, int number)
                                     {
                                         if (cells.size() != 4 || !day::IsName(cells[0]) || !day::IsName(cells[1]) || !day::IsName(cells[2]) || cells[3].empty())
                                         {
                                             return tsv::Fail(error, number, "a question is four columns split by tabs: name, opens, answers, line");
                                         }
                                         questions.push_back({cells[0], cells[1], cells[2], cells[3]});
                                         return true;
                                     });
        if (ok)
        {
            m_questions = std::move(questions);
        }
        return ok;
    }

    /// The photos that change, from the text of data/changed.tsv. On a fault: false, `error` names the line, and none are kept.
    bool ParseChanges(const std::string& table, std::string& error)
    {
        m_changes.clear();
        std::vector<PhotoChange> changes;
        const bool ok = tsv::EachRow(table,
                                     [&](const std::vector<std::string>& cells, int number)
                                     {
                                         const std::vector<std::string>& ids = day::Photos();
                                         if (cells.size() != 3 || std::find(ids.begin(), ids.end(), cells[0]) == ids.end() || !day::IsName(cells[1]) || cells[2].empty())
                                         {
                                             return tsv::Fail(error, number, "a changed photo is three columns split by tabs: photo, flag, line");
                                         }
                                         changes.push_back({cells[0], cells[1], cells[2]});
                                         return true;
                                     });
        if (ok)
        {
            m_changes = std::move(changes);
        }
        return ok;
    }

    /// The lines of the photos that the flags of `day` have changed since this was asked last, each once. Their pictures have a pencil dot
    /// until she has been in them again (Looked).
    std::vector<std::string> ChangedNow(const day::Day& day)
    {
        std::vector<std::string> out;
        for (const PhotoChange& c : m_changes)
        {
            if (day.Has(c.flag) && m_changesTold.insert(c.photo).second)
            {
                out.push_back(c.line);
                m_dotted.insert(c.photo);
            }
        }
        return out;
    }

    /// She is in the photo `id`: what is new in it has been seen.
    void Looked(const std::string& id)
    {
        m_dotted.erase(id);
    }

    const std::vector<Question>& Questions() const
    {
        return m_questions;
    }

    /// The names saved by the flags of `day` that this did not give before, each once: they fade in the corner as she comes back.
    std::vector<std::string> SavedNow(const day::Day& day)
    {
        std::vector<std::string> out;
        if (!day.Has(kCopied))
        {
            return out; // names she has not read say nothing: they go as she copies the list
        }
        for (const Lost& l : m_lost)
        {
            if (day.Has(l.flag) && m_savedTold.count(l.flag) == 0)
            {
                out.push_back(l.shown);
            }
        }
        TellSaved(day);
        return out;
    }

    /// The rings of the saved so far were drawn before the player's eyes (render/SavedNames.h): the list has them from the start.
    void RingedSeen(const day::Day& day)
    {
        SettleList(day);
    }

    /// Both files. On a fault the tables before stay as they were.
    bool Load(const char* lostPath, const char* factsPath, const talk::Talks& people, std::string& error)
    {
        Pages loaded;
        std::string text;
        if (!tsv::ReadFile(lostPath, text, error) || !loaded.ParseLost(text, people, error) ||
            !tsv::ReadFile(factsPath, text, error) || !loaded.ParseFacts(text, error))
        {
            return false;
        }
        m_lost = loaded.m_lost;
        m_facts = loaded.m_facts;
        m_threads = loaded.m_threads;
        return true;
    }

    /// The text of each photo's back, by id (from the map data: DESIGN 3.13 keeps the backs with the spots).
    void SetBacks(const std::map<std::string, std::string>& backs)
    {
        m_backs = backs;
    }

    /// The name of each photo's place, by id.
    void SetPlaces(const std::map<std::string, std::string>& places)
    {
        m_places = places;
    }

    /// The picture of each photo, by id, as the overlay names it (render/OverlayBatch.h AddPicture); a photo without
    /// one is drawn as plain colour.
    void SetPictures(const std::map<std::string, std::string>& pictures)
    {
        m_pictures = pictures;
    }

    /// Whether the fact `name` has a row of data/facts.tsv (its line written or not).
    bool HasRow(const std::string& name) const
    {
        return Row(name) != nullptr;
    }

    /// The facts that an entry of `talks` teaches (learn:NAME) and that have no row of their own. For the test of the shipped data.
    std::vector<std::string> Unwritten(const talk::Talks& talks) const
    {
        std::vector<std::string> out;
        for (const talk::Entry& e : talks.Entries())
        {
            for (const talk::Effect& f : e.then)
            {
                if (f.kind == talk::Effect::Kind::Learn && Row(f.name) == nullptr && !Contains(out, f.name))
                {
                    out.push_back(f.name);
                }
            }
        }
        return out;
    }

    /// The list as `day` stands: each group's heading, then its names in the order of their rows. Empty until the names
    /// are copied from the board at the church door (kCopied, DESIGN 10.6).
    std::vector<ListLine> List(const day::Day& day) const
    {
        if (!day.Has(kCopied))
        {
            return {};
        }
        std::vector<std::string> groups; // in the order of their first row
        for (const Lost& l : m_lost)
        {
            if (!Contains(groups, l.group))
            {
                groups.push_back(l.group);
            }
        }
        std::vector<ListLine> out;
        for (const std::string& g : groups)
        {
            out.push_back({g, true, Ink::Lost});
            for (const Lost& l : m_lost)
            {
                if (l.group != g)
                {
                    continue;
                }
                Ink ink = Ink::Lost;
                if (day.Has(l.flag))
                {
                    ink = m_savedSeen.count(l.flag) > 0 ? Ink::Saved : Ink::Fading;
                }
                out.push_back({l.shown, false, ink});
            }
        }
        return out;
    }

    /// The ten photos, entered or not, with their backs. Once the pictures are given (SetPictures), those without one are left
    /// out: their spot is not on the map yet, and a blank card is a riddle nobody can solve.
    std::vector<AlbumPhoto> Album(const day::Day& day) const
    {
        std::vector<AlbumPhoto> out;
        for (const std::string& id : day::Photos())
        {
            const auto back = m_backs.find(id);
            const auto picture = m_pictures.find(id);
            if (!m_pictures.empty() && picture == m_pictures.end())
            {
                continue;
            }
            out.push_back({id, day.Entered(id), back != m_backs.end() ? back->second : std::string(),
                           picture != m_pictures.end() ? picture->second : std::string(), Label(id, day.Entered(id))});
        }
        return out;
    }

    /// The questions `day` has opened, then its known facts: those with a row in the order of the rows, then the rest by name.
    std::vector<FactLine> Knows(const day::Day& day) const
    {
        std::vector<FactLine> out;
        const auto holds = [&day](const std::string& name) { return day.Has(name) || day.Knows(name); };
        for (const Question& q : m_questions)
        {
            if (holds(q.opens))
            {
                const std::string key = kAsks + q.name;
                out.push_back({key, q.line, m_factsSeen.count(key) == 0, holds(q.answers)});
            }
        }
        for (const auto& row : m_facts)
        {
            if (day.Knows(row.first))
            {
                out.push_back(Line(row.first));
                const auto thread = m_threads.find(row.first);
                out.back().settled = thread != m_threads.end() && day.Has(thread->second);
            }
        }
        for (const std::string& f : day.Facts()) // a std::set: by name
        {
            if (Row(f) == nullptr)
            {
                out.push_back(Line(f));
            }
        }
        return out;
    }

    /// Opens `page` at `sheet` (below 0 counts as 0; past the page's last, render/NotebookPage.h Arrange places the
    /// last, as only the layout knows how many there are) as `day` stands: keeps what it shows (Current) and then
    /// notes the list as seen (the facts: Seen).
    void Show(Page page, const day::Day& day, int sheet = 0)
    {
        m_last = page;
        m_current = Shown{};
        m_current.page = page;
        m_current.sheet = sheet > 0 ? sheet : 0;
        if (page == Page::List)
        {
            m_current.list = List(day);
            SettleList(day);
        }
        else if (page == Page::Album)
        {
            m_current.album = Album(day);
        }
        else if (page == Page::Knows)
        {
            m_current.facts = Sorted(Knows(day));
        }
    }

    /// Notes the facts `names` as seen: their dots go from the next Show on. Given the facts of the open sheet.
    void Seen(const std::vector<std::string>& names)
    {
        for (const std::string& n : names)
        {
            m_factsSeen.insert(n);
        }
    }

    /// Notes all of `day` as seen, with no page shown (after a load or a chapter chosen).
    void Settle(const day::Day& day, const std::set<std::string>& unseen = {})
    {
        SettleList(day);
        TellSaved(day);
        for (const std::string& flag : unseen)
        {
            m_savedSeen.erase(flag);
            m_savedTold.erase(flag);
        }
        m_changesTold.clear();
        m_dotted.clear();
        for (const PhotoChange& c : m_changes)
        {
            if (day.Has(c.flag) && unseen.count(c.flag) == 0)
            {
                m_changesTold.insert(c.photo);
            }
        }
        m_factsSeen = day.Facts();
        for (const FactLine& f : Knows(day)) // the questions too
        {
            m_factsSeen.insert(f.fact);
        }
        m_added = m_factsSeen;
    }

    /// The lines of the facts `day` knows that were not given by Added before, in the order of the page, as written;
    /// they are noted, so each line is given once. A fact learned in a load or a chapter chosen is not new (Settle).
    std::vector<FactLine> Added(const day::Day& day)
    {
        std::vector<FactLine> out;
        for (const FactLine& f : Knows(day))
        {
            if (m_added.insert(f.fact).second) // not given before
            {
                out.push_back(f);
            }
        }
        return out;
    }

    /// The page the notebook opens at (Q): the one shown last, the list at first.
    Page Last() const
    {
        return m_last;
    }

    /// The page as Show last worked it out.
    const Shown& Current() const
    {
        return m_current;
    }

    const std::vector<Lost>& LostRows() const
    {
        return m_lost;
    }

    /// `lines` as the page shows them: what is still open, what was found out, and what is done with (the questions that are answered,
    /// the facts of a thread that is done), each under its heading. WHY the last: six lines about boats that had come home stood over the
    /// one about Suzu, and a first reader went on with the boats. Facts alone need none.
    static std::vector<FactLine> Sorted(const std::vector<FactLine>& lines)
    {
        const auto asks = [](const FactLine& f) { return f.fact.rfind(kAsks, 0) == 0; };
        if (std::none_of(lines.begin(), lines.end(), [&](const FactLine& f) { return asks(f) || f.settled; }))
        {
            return lines;
        }
        std::vector<FactLine> out;
        const auto part = [&](const char* heading, auto belongs)
        {
            bool first = true;
            for (const FactLine& f : lines)
            {
                if (belongs(f))
                {
                    if (first)
                    {
                        out.push_back({std::string(), text::Say(heading), false, false, true});
                        first = false;
                    }
                    out.push_back(f);
                }
            }
        };
        part(kOpenHeading, [&](const FactLine& f) { return asks(f) && !f.struck; });
        part(kFactsHeading, [&](const FactLine& f) { return !asks(f) && !f.settled; });
        part(kDoneHeading, [&](const FactLine& f) { return f.struck || f.settled; });
        return out;
    }

    /// The thread each fact is a clue of, as its flag (data/help.tsv), beside those that data/facts.tsv names.
    void AddThreads(std::map<std::string, std::string> threads)
    {
        m_threads.merge(threads);
    }

    /// Where and when photo `id` was taken, for the print through which it is entered.
    std::string Caption(const std::string& id) const
    {
        return Label(id, true);
    }

  private:
    /// Under the picture of photo `id`. WHY not the place from the start: where Sora stood is what the player looks for.
    std::string Label(const std::string& id, bool entered) const
    {
        const auto place = m_places.find(id);
        const std::string label = entered && place != m_places.end() ? place->second + "\xE3\x83\xBB" + HourWord(id) : HourWord(id);
        return m_dotted.count(id) > 0 ? "\xE3\x83\xBB" + label : label; // the pencil's dot: it shows something else now
    }

    /// Notes the saved of a list that is copied as seen; before that there is no name to fade.
    void SettleList(const day::Day& day)
    {
        m_savedSeen.clear();
        for (const Lost& l : m_lost)
        {
            if (day.Has(kCopied) && day.Has(l.flag))
            {
                m_savedSeen.insert(l.flag);
            }
        }
    }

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

    /// The written line of the fact `name`; nullptr when it has no row.
    const std::string* Row(const std::string& name) const
    {
        for (const auto& row : m_facts)
        {
            if (row.first == name)
            {
                return &row.second;
            }
        }
        return nullptr;
    }

    void TellSaved(const day::Day& day)
    {
        m_savedTold.clear();
        for (const Lost& l : m_lost)
        {
            if (day.Has(l.flag))
            {
                m_savedTold.insert(l.flag);
            }
        }
    }

    FactLine Line(const std::string& fact) const
    {
        const std::string* written = Row(fact);
        const bool empty = written == nullptr || written->empty();
        return {fact, empty ? std::string(1, kPlaceholder) : *written, m_factsSeen.count(fact) == 0};
    }

    static bool AddLost(std::vector<Lost>& lost, const std::vector<std::string>& cells, int number,
                        const talk::Talks& people, std::string& error)
    {
        if (cells.size() != 3 || cells[0].empty())
        {
            return tsv::Fail(error, number, "a person lost has three columns split by tabs: group, flag, person");
        }
        bool thread = false;
        for (const std::string& f : day::Threads())
        {
            thread = thread || f == cells[1];
        }
        if (!thread)
        {
            return tsv::Fail(error, number, "the flag " + cells[1] + " is not one of a thread or a favour");
        }
        Lost l{cells[0], cells[1], cells[2], std::string(1, kPlaceholder)};
        if (l.person != l.shown)
        {
            const talk::Person* p = people.FindPerson(l.person);
            if (p == nullptr)
            {
                return tsv::Fail(error, number, "no person " + l.person + " in data/people.tsv (or ? for none yet)");
            }
            for (const Lost& other : lost)
            {
                if (other.person == l.person)
                {
                    return tsv::Fail(error, number, l.person + " is on the list already");
                }
            }
            l.shown = p->shown;
        }
        lost.push_back(l);
        return true;
    }

    std::vector<Lost> m_lost;
    std::vector<std::pair<std::string, std::string>> m_facts; ///< (name, line) in the order of the page
    std::map<std::string, std::string> m_backs;               ///< photo id to the text of its back
    std::map<std::string, std::string> m_places;              ///< photo id to the name of its place
    std::map<std::string, std::string> m_pictures; ///< by the photo's id
    std::vector<Question> m_questions;
    std::map<std::string, std::string> m_threads; ///< the thread of a fact (AddThreads)
    std::vector<PhotoChange> m_changes;
    std::set<std::string> m_changesTold; ///< the photos ChangedNow has given
    std::set<std::string> m_dotted;      ///< those of them she has not been in since
    std::set<std::string> m_savedTold; ///< the list's flags SavedNow has given
    std::set<std::string> m_savedSeen; ///< the list's flags set when the list was last shown
    std::set<std::string> m_factsSeen; ///< the facts on a sheet of the page of facts shown, or settled
    std::set<std::string> m_added;     ///< the facts Added has given, or settled
    Page m_last = Page::List;
    Shown m_current;
};

} // namespace dl::pages
