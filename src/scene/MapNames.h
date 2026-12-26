// MapNames.h - the names of places printed on the map page (docs/DESIGN.md 10.4): data/mapnames.tsv says which places have one and how it
// reads. Where a place is stays in the table that has it already, the town file or data/ending.tsv, so a moved house takes its name along.
// Rows:   place, name; split by tabs. The order is the order of weight: where two names would touch, the later one is left out until the
//         map is zoomed (render/MapView.h DrawNames).
// Rejected: every named place of the town file. There are 80 of them, most for whoever builds the map.
// Plain C++, no Windows: tested without a window (tests/test_map.cpp).
#pragma once

#include "scene/Tsv.h"

#include <string>
#include <utility>
#include <vector>

namespace dl::mapnames
{

struct Name
{
    std::string place; ///< of the town file, or a place of data/ending.tsv
    std::string shown; ///< on the paper
};

/// The rows of `table`; false with the line in `error` for a row that is not two cells, or a place given twice, and `out` stays.
inline bool Parse(const std::string& table, std::vector<Name>& out, std::string& error)
{
    std::vector<Name> rows;
    const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number) {
        if (cells.size() != 2 || cells[0].empty() || cells[1].empty())
        {
            return tsv::Fail(error, number, "a row is a place and its name");
        }
        for (const Name& n : rows)
        {
            if (n.place == cells[0])
            {
                return tsv::Fail(error, number, "a place has one name");
            }
        }
        rows.push_back({cells[0], cells[1]});
        return true;
    });
    if (ok)
    {
        out = std::move(rows);
    }
    return ok;
}

inline bool Load(const char* path, std::vector<Name>& out, std::string& error)
{
    std::string text;
    return tsv::ReadFile(path, text, error) && Parse(text, out, error);
}

} // namespace dl::mapnames
