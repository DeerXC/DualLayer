// Tsv.h - the reading of the game's tables of text (data/people.tsv, data/talk.tsv, data/beats.tsv): a file read
// whole, and its rows split at tabs. A row that is empty or starts with # is skipped; a file saved with Windows line
// ends, or with a UTF-8 byte-order mark, reads the same. Plain C++, no Windows: tested through the tables that use it
// (tests/test_talk.cpp, tests/test_beats.cpp).
#pragma once

#include <fstream>
#include <sstream>
#include <cmath>
#include <string>
#include <vector>

namespace dl::tsv
{

/// The whole of the file at `path` into `text`, a UTF-8 byte-order mark in front left out: Notepad may write one,
/// and it would stick to the first row's first cell (core/Config.cpp LoadFile skips it alike). False, with `error`
/// said, when it cannot be opened.
inline bool ReadFile(const char* path, std::string& text, std::string& error)
{
    std::ifstream file(path, std::ios::binary);
    if (!file)
    {
        error = std::string("cannot open ") + path;
        return false;
    }
    std::ostringstream all;
    all << file.rdbuf();
    text = all.str();
    if (text.size() >= 3 && text.compare(0, 3, "\xEF\xBB\xBF") == 0)
    {
        text.erase(0, 3);
    }
    return true;
}

/// Calls row(cells, number) for every row of `text` that is not empty or a comment, `number` counted from 1 over all
/// the lines; stops at the first false, and returns false then.
template <typename Row>
bool EachRow(const std::string& text, Row row)
{
    std::istringstream in(text);
    std::string line;
    int number = 0;
    while (std::getline(in, line))
    {
        ++number;
        if (!line.empty() && line.back() == '\r')
        {
            line.pop_back(); // a file saved with Windows line ends
        }
        if (line.empty() || line[0] == '#')
        {
            continue;
        }
        std::vector<std::string> cells;
        std::size_t from = 0;
        for (std::size_t tab = line.find('\t'); tab != std::string::npos; tab = line.find('\t', from))
        {
            cells.push_back(line.substr(from, tab - from));
            from = tab + 1;
        }
        cells.push_back(line.substr(from));
        if (!row(cells, number))
        {
            return false;
        }
    }
    return true;
}

/// The words of `text` split by spaces.
inline std::vector<std::string> Words(const std::string& text)
{
    std::istringstream in(text);
    std::vector<std::string> out;
    for (std::string w; in >> w;)
    {
        out.push_back(w);
    }
    return out;
}

/// "line N: why" into `error`; false, so that a refusal is one statement.
inline bool Fail(std::string& error, int number, const std::string& why)
{
    error = "line " + std::to_string(number) + ": " + why;
    return false;
}

/// Exactly `count` finite numbers of `cell` into `out`.
inline bool Numbers(const std::string& cell, int count, float* out)
{
    std::istringstream in(cell);
    for (int i = 0; i < count; ++i)
    {
        if (!(in >> out[i]) || !std::isfinite(out[i]))
        {
            return false;
        }
    }
    std::string rest;
    return !(in >> rest);
}

} // namespace dl::tsv
