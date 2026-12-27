// Day.h - all the progress of a game in one place (docs/DESIGN.md 4 and 12.1): the flags of the threads and favours,
// the known facts, whom Nagi talked with in which moment, the photos entered and where the things that move were
// left. The props shown, the conditions of talk (scene/Talk.h), the list, help and the ending ask only a Day.
// The moments stand still (3.12), so no time of day is kept. What she knows, whom she talked with and the photos
// entered only grow; the flag of a thread is a result, worked out again on each return to the night, and may be cleared
// (scene/Ties.h), and a thing moved again stands in its new place. A move keeps the
// moment it was made in, as a change carries forward only (3.3): a thing stands where its latest move of that moment
// or an earlier one left it, in the order noon, evening, night.
// Saving: one slot, written on each return to the night as text of key = value lines that a person can open and read,
// read back with the game's INI reader (core/Config.h). Each kind of record is one key holding a list split by spaces,
// as the reader cannot list the keys of a section; a name is letters, digits and _ so that a list splits cleanly.
// Text by key lets a later version read an old save key by key: an old key kept, a new key missing from it given a
// default. Version 1 refuses a save of every other version, never half read, because there is no other version yet.
// One key is there only when it has something to hold, `unseen`: a save written before it is read as well.
// A damaged save is refused as well: cut short (its last line, end = 1, is missing), with a line that is not
// key = value, or with a key unknown or written twice. The text is written whole to a .tmp file beside the save, sent
// on to the disk, and then renamed over the save, so a write stopped half-way, or a power cut, leaves the old save as
// it was. A binary save was rejected (12.1): it cannot be read by eye, a later version would have to know each old
// layout byte by byte to read an old save, and a save is small anyway.
// Plain C++ and the C library (the flush to the disk is _commit on Windows, fsync elsewhere): tested without a window
// (tests/test_day.cpp).
#pragma once

#include "core/Config.h"

#include <cstddef>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <system_error>
#include <utility>
#include <vector>

#ifdef _WIN32
#include <io.h> // _commit
#else
#include <unistd.h> // fsync
#endif

namespace dl::day
{

enum class Moment
{
    Night,
    Noon,
    Evening,
};

/// The word of a moment in a save and in the talks: "night", "noon", "evening".
inline const char* MomentWord(Moment m)
{
    return m == Moment::Night ? "night" : m == Moment::Noon ? "noon" : "evening";
}

/// The moment of `word` into `out`; false for anything else.
inline bool MomentOf(const std::string& word, Moment& out)
{
    for (Moment m : {Moment::Night, Moment::Noon, Moment::Evening})
    {
        if (word == MomentWord(m))
        {
            out = m;
            return true;
        }
    }
    return false;
}

/// The ten photos of the tin box (DESIGN 3.13): six of noon, four of evening.
inline const std::vector<std::string>& Photos()
{
    static const std::vector<std::string> ids = {"N1", "N2", "N3", "N4", "N5", "N6", "E1", "E2", "E3", "E4"};
    return ids;
}

/// The flags the threads set when they are done (DESIGN 4, the list: each saved name belongs to one): the aerial,
/// the sea watch, the stair, the two favours and the finale.
inline const std::vector<std::string>& Threads()
{
    static const std::vector<std::string> flags = {"aerial", "sea_watch", "stair", "awning", "candles", "sora"};
    return flags;
}

/// A name a Day keeps: letters, digits and _, at least one.
inline bool IsName(const std::string& name)
{
    if (name.empty())
    {
        return false;
    }
    for (char c : name)
    {
        const bool letter = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z');
        if (!letter && !(c >= '0' && c <= '9') && c != '_')
        {
            return false;
        }
    }
    return true;
}

/// `text` into a new file at `path`, and on the disk when this returns true. A write passes through two buffers:
/// the C library's, emptied into the system by fflush, and the system's cache, written to the disk later at a
/// time of its own. A rename can reach the disk before the cached text, so after a power cut the file's name would
/// stand on an empty file; _commit (Windows) and fsync (elsewhere) wait until the text itself is on the disk.
inline bool WriteToDisk(const std::filesystem::path& path, const std::string& text)
{
    std::FILE* file = nullptr;
#ifdef _WIN32
    if (_wfopen_s(&file, path.c_str(), L"wb") != 0) // a wide name, as path is on Windows
    {
        return false;
    }
#else
    file = std::fopen(path.c_str(), "wb");
#endif
    if (file == nullptr)
    {
        return false;
    }
    bool ok = std::fwrite(text.data(), 1, text.size(), file) == text.size();
    ok = ok && std::fflush(file) == 0; // the library's buffer into the system
#ifdef _WIN32
    ok = ok && _commit(_fileno(file)) == 0; // the system's cache onto the disk
#else
    ok = ok && fsync(fileno(file)) == 0;
#endif
    ok = std::fclose(file) == 0 && ok; // closed even when a step before failed
    return ok;
}

/// `text` written whole to `path` + ".tmp" beside it, on the disk and checked (WriteToDisk), then renamed over `path`,
/// so the old file is replaced only by a whole new one. False when the file cannot be written; the old file is then
/// kept and no .tmp is left. The save (Day::SaveFile) and the settings file (scene/Menu.h) are written so.
inline bool WriteWholeFile(const std::filesystem::path& path, const std::string& text)
{
    std::filesystem::path temp = path;
    temp += ".tmp"; // the same name with .tmp added, in the same folder
    const bool written = WriteToDisk(temp, text);
    std::error_code failed;
    if (written)
    {
        std::filesystem::rename(temp, path, failed); // replaces the old file when there is one
    }
    if (!written || failed)
    {
        std::error_code ignored;
        std::filesystem::remove(temp, ignored); // what was written of the .tmp, if anything
        return false;
    }
    return true;
}

class Day
{
  public:
    static constexpr int kVersion = 1; ///< of the save; a save of another version is refused

    /// Sets the flag `name`. False (and nothing set) for a name that is not a name.
    bool Set(const std::string& name)
    {
        if (!IsName(name))
        {
            return false;
        }
        m_flags.insert(name);
        return true;
    }

    /// The flag `name` is not set any more: what it stood for was undone.
    void Clear(const std::string& name)
    {
        m_flags.erase(name);
    }

    bool Has(const std::string& name) const
    {
        return m_flags.count(name) > 0;
    }

    /// Adds the known fact `name` (the notebook's page of what she knows). False for a name that is not a name.
    bool Learn(const std::string& name)
    {
        if (!IsName(name))
        {
            return false;
        }
        if (m_facts.insert(name).second)
        {
            m_trail.push_back(name);
        }
        return true;
    }

    bool Knows(const std::string& name) const
    {
        return m_facts.count(name) > 0;
    }

    /// Notes that Nagi talked with `person` in `moment`. False for a name that is not a name.
    bool Talk(const std::string& person, Moment moment)
    {
        if (!IsName(person))
        {
            return false;
        }
        m_talked.insert({person, moment});
        return true;
    }

    /// Whether she talked with `person` in `moment`.
    bool Talked(const std::string& person, Moment moment) const
    {
        return m_talked.count({person, moment}) > 0;
    }

    /// Whether she talked with `person` in any moment (false: the next talk is their first meeting).
    bool Met(const std::string& person) const
    {
        for (Moment m : {Moment::Night, Moment::Noon, Moment::Evening})
        {
            if (Talked(person, m))
            {
                return true;
            }
        }
        return false;
    }

    /// Notes that the photo `id` (one of Photos) was entered. False for another id.
    bool Enter(const std::string& id)
    {
        for (const std::string& p : Photos())
        {
            if (p == id)
            {
                m_entered.insert(id);
                return true;
            }
        }
        return false;
    }

    bool Entered(const std::string& id) const
    {
        return m_entered.count(id) > 0;
    }

    /// Leaves the thing `thing` at `place` in `moment` (the bunting line tied to the lamp pole at noon, or to the aerial in
    /// the evening: scene/Ties.h), in place of where it was left before in that moment. False for names that are not
    /// names.
    bool Move(const std::string& thing, Moment moment, const std::string& place)
    {
        if (!IsName(thing) || !IsName(place))
        {
            return false;
        }
        m_moved[{thing, moment}] = place;
        return true;
    }

    /// Takes back the move of `thing` made in `moment`: what was left there earlier in the day counts again.
    void Unmove(const std::string& thing, Moment moment)
    {
        m_moved.erase({thing, moment});
    }

    /// Where `thing` stands in `moment`: where its latest move of that moment or an earlier one left it (DESIGN 3.3:
    /// noon carries into the evening and the night, the evening into the night, the night into neither). "" when no
    /// such move was made (it stands where the map puts it).
    std::string Where(const std::string& thing, Moment moment) const
    {
        std::string place;
        // The order a change carries forward in; the order of Moment starts at the night, the base, instead.
        for (Moment m : {Moment::Noon, Moment::Evening, Moment::Night})
        {
            const auto at = m_moved.find({thing, m});
            if (at != m_moved.end())
            {
                place = at->second; // a later moment's move replaces an earlier one's
            }
            if (m == moment)
            {
                break; // the moments after the one asked about change nothing in it
            }
        }
        return place;
    }

    const std::set<std::string>& Flags() const
    {
        return m_flags;
    }

    const std::set<std::string>& Facts() const
    {
        return m_facts;
    }

    /// The known facts in the order she learned them, the newest last (help::Clues::Followed).
    const std::vector<std::string>& Trail() const
    {
        return m_trail;
    }

    /// What a picture of `moment` can show of this Day, as a text: the flags, and the moves of that moment and the earlier ones
    /// (Where). Equal texts, equal pictures (scene/PhotoQueue.h StateKey).
    std::string Seen(Moment moment) const
    {
        std::ostringstream out;
        out << MomentWord(moment) << Joined(m_flags);
        for (const auto& m : m_moved)
        {
            const Moment at = m.first.second;
            if (at == moment || (at == Moment::Noon && moment == Moment::Evening) || moment == Moment::Night)
            {
                out << " " << m.first.first << ":" << MomentWord(at) << ":" << m.second;
            }
        }
        return out.str();
    }

    /// The flags whose result the night has not shown yet (`shown`: those it has), kept as the game is left: the next one shows them first.
    void KeepUnseen(const std::set<std::string>& shown)
    {
        m_unseen.clear();
        for (const std::string& flag : m_flags)
        {
            if (shown.count(flag) == 0)
            {
                m_unseen.insert(flag);
            }
        }
    }

    /// Those of the save this Day was read from; given once.
    std::set<std::string> TakeUnseen()
    {
        return std::exchange(m_unseen, {});
    }

    /// The text of a save of this Day.
    std::string Save() const
    {
        std::ostringstream out;
        out << "# DualLayer save (docs/DESIGN.md 4 and 12.1; scene/Day.h): the progress of one game\n";
        out << "[day]\n";
        out << "version = " << kVersion << "\n";
        out << "flags =" << Joined(m_flags) << "\n";
        out << "facts =" << Joined(m_trail) << "\n"; // in the order learned; an older save has them by name
        out << "talked =";
        for (const auto& t : m_talked)
        {
            out << " " << t.first << ":" << MomentWord(t.second);
        }
        out << "\n";
        out << "photos =" << Joined(m_entered) << "\n";
        out << "moved =";
        for (const auto& m : m_moved)
        {
            out << " " << m.first.first << ":" << MomentWord(m.first.second) << ":" << m.second; // bunting_line:noon:lamp_pole
        }
        out << "\n";
        if (!m_unseen.empty())
        {
            out << "unseen =" << Joined(m_unseen) << "\n";
        }
        out << "end = 1\n"; // the last line: a save without it was cut short
        return out.str();
    }

    /// This Day from the text of a save. On a fault (another version, a line that is not key = value, no end line, a
    /// key unknown or written twice, a word that is not a name, or not a pair, or in moved not thing:moment:place):
    /// false, `error` says why, and this Day is left as it was. A UTF-8 byte-order mark in front (a save edited in
    /// Notepad may get one) is skipped.
    bool Load(const std::string& text, std::string& error)
    {
        // The mark is skipped here rather than in LoadFile, so a save's text is read alike however it came.
        const bool marked = text.size() >= 3 && text.compare(0, 3, "\xEF\xBB\xBF") == 0;
        Config config;
        const Config::ParseResult parsed = config.ParseString(marked ? text.substr(3) : text);
        const std::string cut = "the save is cut short: its last line, end = 1, is missing";
        if (!config.Has("day", "version"))
        {
            // a save cut before its version line has neither; one with an end line had its version taken out
            error = config.GetInt("day", "end", 0) == 1 ? "the save has no version" : cut;
            return false;
        }
        const int version = config.GetInt("day", "version", 0);
        if (version != kVersion)
        {
            error = "a save of version " + std::to_string(version) + "; this game reads version " +
                    std::to_string(kVersion);
            return false;
        }
        if (!parsed.errors.empty())
        {
            error = "the save's " + parsed.errors.front(); // "line N: reason"
            return false;
        }
        if (config.GetInt("day", "end", 0) != 1)
        {
            error = cut;
            return false;
        }
        // Each key once and no other: the reader keeps the last of a key written twice and passes over a key it is
        // never asked for, so both would lose records without a word.
        for (const std::string& key : Keys())
        {
            if (!config.Has("day", key))
            {
                error = "the save has no " + key;
                return false;
            }
        }
        if (parsed.entries != static_cast<int>(Keys().size()) + (config.Has("day", "unseen") ? 1 : 0))
        {
            error = "the save has a key that is not one of its own, or one key twice";
            return false;
        }
        Day read;
        for (const std::string& w : Words(config.GetString("day", "flags", "")))
        {
            if (!read.Set(w))
            {
                return Fail(error, "flags", w);
            }
        }
        for (const std::string& w : Words(config.GetString("day", "facts", "")))
        {
            if (!read.Learn(w))
            {
                return Fail(error, "facts", w);
            }
        }
        for (const std::string& w : Words(config.GetString("day", "talked", "")))
        {
            const auto [person, word] = Pair(w);
            Moment moment = Moment::Night;
            if (!MomentOf(word, moment) || !read.Talk(person, moment))
            {
                return Fail(error, "talked", w);
            }
        }
        for (const std::string& w : Words(config.GetString("day", "photos", "")))
        {
            if (!read.Enter(w))
            {
                return Fail(error, "photos", w);
            }
        }
        for (const std::string& w : Words(config.GetString("day", "moved", "")))
        {
            const auto [thing, rest] = Pair(w); // thing:moment:place
            const auto [word, place] = Pair(rest);
            Moment moment = Moment::Night;
            if (!MomentOf(word, moment) || !read.Move(thing, moment, place))
            {
                return Fail(error, "moved", w);
            }
        }
        for (const std::string& w : Words(config.GetString("day", "unseen", "")))
        {
            if (!read.Has(w))
            {
                return Fail(error, "unseen", w);
            }
            read.m_unseen.insert(w);
        }
        *this = std::move(read);
        return true;
    }

    /// Writes the save to `path` by WriteWholeFile: the old save is replaced only by a whole new one, on the disk.
    /// False when the file cannot be written; the old save is then kept and no .tmp is left. `path` is wide on
    /// Windows, so a folder named outside the system code page opens as well (LoadFile too).
    bool SaveFile(const std::filesystem::path& path) const
    {
        return WriteWholeFile(path, Save());
    }

    /// Reads the save at `path` (Load). False when it cannot be opened or read.
    bool LoadFile(const std::filesystem::path& path, std::string& error)
    {
        std::ifstream file(path, std::ios::binary);
        if (!file)
        {
            // as UTF-8: path.string() converts to the system code page and fails on a name outside it
            const std::u8string name = path.u8string();
            error = "cannot open " + std::string(name.begin(), name.end());
            return false;
        }
        std::ostringstream all;
        all << file.rdbuf();
        return Load(all.str(), error);
    }

  private:
    /// The keys every save has, in the order Save writes them; each stands once.
    static const std::vector<std::string>& Keys()
    {
        static const std::vector<std::string> keys = {"version", "flags", "facts", "talked", "photos", "moved", "end"};
        return keys;
    }

    template <typename Names>
    static std::string Joined(const Names& names)
    {
        std::string out;
        for (const std::string& n : names)
        {
            out += " " + n;
        }
        return out;
    }

    static std::vector<std::string> Words(const std::string& text)
    {
        std::istringstream in(text);
        std::vector<std::string> out;
        for (std::string w; in >> w;)
        {
            out.push_back(w);
        }
        return out;
    }

    /// "a:b" split at its first colon ("a:b:c" gives "a" and "b:c"); a word with none gives ("", "") (not names, so
    /// refused).
    static std::pair<std::string, std::string> Pair(const std::string& word)
    {
        const std::size_t colon = word.find(':');
        if (colon == std::string::npos)
        {
            return {};
        }
        return {word.substr(0, colon), word.substr(colon + 1)};
    }

    static bool Fail(std::string& error, const char* key, const std::string& word)
    {
        error = std::string("the save's ") + key + " has \"" + word + "\", which is not one";
        return false;
    }

    std::set<std::string> m_flags;
    std::set<std::string> m_facts;
    std::vector<std::string> m_trail; ///< m_facts in the order learned
    std::set<std::string> m_unseen; ///< of m_flags
    std::set<std::pair<std::string, Moment>> m_talked;
    std::set<std::string> m_entered;
    std::map<std::pair<std::string, Moment>, std::string> m_moved; ///< (thing, moment of the move) to the place
};

/// The conditions of a row (data/aims.tsv, passing.tsv), split by spaces: noon, evening, night, a flag, a known fact, or
/// THING=PLACE where a thing stands (data/ties.tsv), each with ! before it for not. False when one is no name.
inline bool ReadConditions(const std::string& cell, std::vector<std::string>& out)
{
    std::istringstream words(cell);
    for (std::string w; words >> w;)
    {
        const std::string name = w.front() == '!' ? w.substr(1) : w;
        const std::size_t is = name.find('=');
        if (!IsName(name.substr(0, is)) || (is != std::string::npos && !IsName(name.substr(is + 1))))
        {
            return false;
        }
        out.push_back(w);
    }
    return true;
}

/// Whether all of `when` hold for the day in this moment.
inline bool Holds(const std::vector<std::string>& when, const Day& day, Moment moment)
{
    for (const std::string& c : when)
    {
        const bool no = c.front() == '!';
        const std::string name = no ? c.substr(1) : c;
        Moment at = Moment::Night;
        const std::size_t is = name.find('=');
        const bool yes = is != std::string::npos ? day.Where(name.substr(0, is), moment) == name.substr(is + 1)
                         : MomentOf(name, at)    ? at == moment
                                                 : day.Has(name) || day.Knows(name);
        if (yes == no)
        {
            return false;
        }
    }
    return true;
}

} // namespace dl::day
