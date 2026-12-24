// Text.h - the language of the words on the screen (docs/DESIGN.md 1.1: the island speaks Japanese).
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

/// How long `line` (UTF-8) takes to read, UNITS: seconds: the time the eye needs to leave the picture for it, and about six
/// characters of Japanese a second. TUNE: 1 .. 2, 0.12 .. 0.25
inline float ReadSeconds(const std::string& line)
{
    std::size_t letters = 0;
    for (const char c : line)
    {
        letters += (static_cast<unsigned char>(c) & 0xC0u) != 0x80u ? 1u : 0u; // the first byte of a character is any but 10xxxxxx
    }
    return 1.5f + 0.16f * static_cast<float>(letters);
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
