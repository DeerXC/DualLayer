// Portraits.h - the instant-photo portraits of a talk (docs/DESIGN.md 3.11), from data/portraits.tsv: which people
// have a card for which face, and the file each is drawn from once it is made (until then a placeholder card,
// render/Subtitle.h). A person with no row has a name only, as the crowd does.
// Rows:    three columns split by tabs:
//            name  as data/people.tsv names the person
//            face  neutral, smile, surprise or sorrow (scene/Talk.h Face)
//            file  a PNG under data/portraits/, or empty while none is made
//          A line that starts with # is a comment. A fault is refused with its line number, and nothing is kept.
// Checks:  the name is a person of data/people.tsv; one row for each name and face; a person with a row has all four
//          faces (DESIGN 3.11: four each), so a change of face never finds no card. Load also finds every named file
//          in the folder portraits/ beside the table, so a file misnamed or not yet copied is refused at its row.
// Plain C++, no Windows: tested without a window (tests/test_subtitle.cpp).
#pragma once

#include "scene/Talk.h"
#include "scene/Tsv.h"

#include <filesystem>
#include <string>
#include <vector>

namespace dl::portraits
{

struct PortraitInfo
{
    std::string name;
    talk::Face face = talk::Face::Neutral;
    std::string file; ///< "" while none is made
    int row = 0;
};

class Portraits
{
  public:
    static constexpr int kFaces = 4; ///< neutral, smile, surprise, sorrow

    /// The list from the text of data/portraits.tsv, its names checked against `people`. On a fault: false, `error`
    /// names the line, and none are kept.
    bool Parse(const std::string& table, const talk::Talks& people, std::string& error)
    {
        std::vector<PortraitInfo> cards;
        bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                               { return AddRow(cards, cells, number, people, error); });
        for (std::size_t i = 0; ok && i < cards.size(); ++i)
        {
            int faces = 0;
            for (const PortraitInfo& c : cards)
            {
                faces += c.name == cards[i].name ? 1 : 0;
            }
            if (faces != kFaces)
            {
                ok = tsv::Fail(error, cards[i].row, cards[i].name + " has " + std::to_string(faces) +
                                                         " faces; a person with a portrait has all four");
            }
        }
        m_cards = ok ? cards : std::vector<PortraitInfo>();
        return ok;
    }

    /// Parse of the file at `path`, and every named file found in the folder portraits/ beside it (data/portraits/
    /// for data/portraits.tsv). A file that is not there is refused at its row, and none are kept.
    bool Load(const char* path, const talk::Talks& people, std::string& error)
    {
        std::string text;
        if (!tsv::ReadFile(path, text, error) || !Parse(text, people, error))
        {
            return false;
        }
        const std::filesystem::path folder = std::filesystem::path(path).parent_path() / "portraits";
        for (const PortraitInfo& c : m_cards)
        {
            // WHY from a u8string: the table is UTF-8, and a narrow string is read in the ANSI code page, so a name
            // such as a kanji one would name another file
            const std::filesystem::path file =
                folder / std::filesystem::path(std::u8string(c.file.begin(), c.file.end()));
            if (!c.file.empty() && !std::filesystem::exists(file))
            {
                const std::u8string shown = file.generic_u8string();
                tsv::Fail(error, c.row, std::string(shown.begin(), shown.end()) + " is not there");
                m_cards.clear(); // after the message: `c` is one of the cards
                return false;
            }
        }
        return true;
    }

    /// The card of `name` with `face`; nullptr for a person with a name only.
    const PortraitInfo* Find(const std::string& name, talk::Face face) const
    {
        for (const PortraitInfo& c : m_cards)
        {
            if (c.name == name && c.face == face)
            {
                return &c;
            }
        }
        return nullptr;
    }

    const std::vector<PortraitInfo>& Cards() const
    {
        return m_cards;
    }

  private:
    static bool AddRow(std::vector<PortraitInfo>& cards, const std::vector<std::string>& cells, int number,
                       const talk::Talks& people, std::string& error)
    {
        if (cells.size() != 3)
        {
            return tsv::Fail(error, number, "a portrait has three columns split by tabs");
        }
        PortraitInfo c;
        c.row = number;
        c.name = cells[0];
        if (people.FindPerson(c.name) == nullptr)
        {
            return tsv::Fail(error, number, "no person " + c.name + " in data/people.tsv");
        }
        if (cells[1].empty() || !talk::ParseFace(cells[1], c.face))
        {
            return tsv::Fail(error, number, "a face is neutral, smile, surprise or sorrow");
        }
        for (const PortraitInfo& other : cards)
        {
            if (other.name == c.name && other.face == c.face)
            {
                return tsv::Fail(error, number, c.name + " has this face in a row already");
            }
        }
        c.file = cells[2];
        // a plain name with something before ".png": no folder, so the file stays in data/portraits/
        const std::size_t dot = c.file.rfind('.');
        const bool plain = c.file.find_first_of("/\\:") == std::string::npos;
        if (!c.file.empty() && (!plain || dot == std::string::npos || dot == 0 || c.file.substr(dot) != ".png"))
        {
            return tsv::Fail(error, number, "a file is the name of a .png in data/portraits/, or empty");
        }
        cards.push_back(c);
        return true;
    }

    std::vector<PortraitInfo> m_cards;
};

} // namespace dl::portraits
