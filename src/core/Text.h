// Text.h - the language of the words on the screen (docs/DESIGN.md 1.2: the island speaks Japanese).
// Rule:      the game keeps every line in English, as the town file, the notebook and the prompts have it, and the screen
//            says it in the language of [text] language at the moment it is drawn (render/Hud.h, render/MapView.h). The
//            English line is the key, as in gettext: a line with no row is said in English, so a missing row is seen,
//            never a blank.
// Table:     data/text_ja.tsv, UTF-8: a row is the English line, one tab, its Japanese; a line that starts with # is a
//            comment. A row without exactly one tab, an empty half or an English line given twice is refused with its
//            line number (a broken table never half loads). tests/test_text.cpp holds the table to every line the
//            game can show, and every character of it to a baked glyph (render/Font12.h).
// One table: the screen asks Say(), which reads the table of Lines(); the game loads it once at the start.
// Plain C++, no Windows, no Direct3D: tested without a window (tests/test_text.cpp).
#pragma once

#include <algorithm>
#include <cstddef>
#include <fstream>
#include <sstream>
#include <string>
#include <unordered_map>

namespace dl::text
{

class Table
{
  public:
    /// Reads a table from its text. On a fault: false, `error` names the line, and the table is left empty.
    bool Parse(const std::string& tsv, std::string& error)
    {
        m_rows.clear();
        std::istringstream in(tsv);
        std::string line;
        int number = 0;
        while (std::getline(in, line))
        {
            ++number;
            if (!line.empty() && line.back() == '\r')
            {
                line.pop_back(); // a table saved with Windows line ends
            }
            if (line.empty() || line[0] == '#')
            {
                continue;
            }
            const std::size_t tab = line.find('\t');
            const bool one = tab != std::string::npos && line.find('\t', tab + 1) == std::string::npos;
            if (!one || tab == 0 || tab + 1 == line.size())
            {
                return Fail(error, number, "a row is an English line, one tab and its Japanese");
            }
            if (!m_rows.emplace(line.substr(0, tab), line.substr(tab + 1)).second)
            {
                return Fail(error, number, "this English line has a row already");
            }
        }
        return true;
    }

    /// Reads the table of the file at `path`.
    bool Load(const char* path, std::string& error)
    {
        std::ifstream file(path, std::ios::binary);
        if (!file)
        {
            m_rows.clear();
            error = std::string("cannot open ") + path;
            return false;
        }
        std::ostringstream all;
        all << file.rdbuf();
        return Parse(all.str(), error);
    }

    /// On: Say gives the Japanese of a line that has a row. Off (the English of [text] language): every line as it is.
    void Use(bool on)
    {
        m_on = on;
    }

    /// The line `en` in the language of the screen.
    const char* Say(const char* en) const
    {
        if (!m_on || en == nullptr)
        {
            return en;
        }
        const auto hit = m_rows.find(en);
        return hit == m_rows.end() ? en : hit->second.c_str();
    }

    bool Has(const std::string& en) const
    {
        return m_rows.count(en) != 0;
    }
    const std::unordered_map<std::string, std::string>& Rows() const
    {
        return m_rows;
    }

  private:
    bool Fail(std::string& error, int number, const char* what)
    {
        m_rows.clear(); // a broken table never half loads
        error = "data/text_ja.tsv line " + std::to_string(number) + ": " + what;
        return false;
    }

    std::unordered_map<std::string, std::string> m_rows;
    bool m_on = false;
};

/// How many characters `line` (UTF-8) has: the first byte of a character is any but 10xxxxxx.
inline std::size_t Letters(const std::string& line)
{
    return static_cast<std::size_t>(std::count_if(line.begin(), line.end(), [](char c) { return (static_cast<unsigned char>(c) & 0xC0u) != 0x80u; }));
}

/// How long `line` takes to read, UNITS: seconds: for a short one the time the eye needs to leave the picture for it, for a long one the
/// four characters a second that Japanese film subtitles keep to. TUNE: 1 .. 2, 0.12 .. 0.25
inline float ReadSeconds(const std::string& line)
{
    const float letters = static_cast<float>(Letters(line));
    return std::max(1.5f + 0.16f * letters, letters / 4.0f);
}

/// How many characters of `line` have been spoken after `seconds` at `perSecond` characters a second (0 or less: all of them). A breath is
/// taken after a sign of a pause, the longest at the end of a sentence; none after the last character, so a line is whole as it ends.
inline std::size_t Spoken(const std::string& line, float seconds, float perSecond)
{
    const std::size_t all = Letters(line);
    if (!(perSecond > 0.0f))
    {
        return all;
    }
    std::size_t spoken = 0;
    float at = 0.0f; // when the character is there
    for (std::size_t i = 0; i < line.size();)
    {
        std::size_t next = i + 1;
        while (next < line.size() && (static_cast<unsigned char>(line[next]) & 0xC0u) == 0x80u)
        {
            ++next;
        }
        at += 1.0f / perSecond;
        if (at > seconds)
        {
            break;
        }
        ++spoken;
        const std::string sign = line.substr(i, next - i);
        if (sign == "\xE3\x80\x82" || sign == "\xEF\xBC\x9F" || sign == "\xEF\xBC\x81") // the full stop, the question mark, the exclamation mark
        {
            at += 0.25f; // UNITS: seconds. TUNE: 0.15 .. 0.4
        }
        else if (sign == "\xE2\x80\xA6" || sign == "\xE3\x80\x81") // the ellipsis, the comma
        {
            at += 0.12f; // UNITS: seconds; an ellipsis is two of them. TUNE: 0.08 .. 0.2
        }
        i = next;
    }
    return spoken;
}

/// The table of the game (loaded at the start by app/TownSession.cpp).
inline Table& Lines()
{
    static Table table;
    return table;
}

/// The line `en` in the language of the screen.
inline const char* Say(const char* en)
{
    return Lines().Say(en);
}

} // namespace dl::text
