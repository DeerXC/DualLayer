// Sources.h - the places of the point sounds (docs/DESIGN.md 10.8): data/sources.tsv ties a sound to a thing of the map,
// with the distances of its fall-off and a flag of the day that lets it be heard.
// Threading: none. Plain C++, no Windows: tested without a device (tests/test_sources.cpp).
#pragma once

#include "scene/Day.h"
#include "scene/Tsv.h"
#include "sound/Mix.h"
#include "sound/SoundList.h"

#include <cmath>
#include <cstdlib>
#include <string>
#include <vector>

namespace dl::sound
{

struct Source
{
    std::string sound;
    std::string thing;
    float inner = 0.0f; ///< UNITS: metres
    float outer = 0.0f; ///< UNITS: metres
    std::string flag;   ///< empty: always
    bool without = false; ///< heard while the flag is not set

    bool Heard(const day::Day& day) const
    {
        return flag.empty() || day.Has(flag) != without;
    }
};

class Sources
{
  public:
    /// Reads the table; false with the line's fault in `error`, and nothing is changed.
    bool Parse(const std::string& table, const SoundList& sounds, std::string& error)
    {
        std::vector<Source> rows;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return Add(rows, cells, number, sounds, error); });
        if (ok)
        {
            m_rows = rows;
        }
        return ok;
    }

    bool Load(const char* path, const SoundList& sounds, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, sounds, error);
    }

    const std::vector<Source>& All() const
    {
        return m_rows;
    }

  private:
    static bool Metres(const std::string& cell, float& out)
    {
        char* end = nullptr;
        out = std::strtof(cell.c_str(), &end);
        return !cell.empty() && *end == '\0' && std::isfinite(out) && out >= 0.0f;
    }

    static bool Add(std::vector<Source>& rows, const std::vector<std::string>& cells, int number, const SoundList& sounds,
                    std::string& error)
    {
        if (cells.size() != 5)
        {
            return tsv::Fail(error, number, "a source has five columns: sound, thing, inner, outer, when");
        }
        Source s;
        s.sound = cells[0];
        const SoundInfo* info = sounds.Find(s.sound);
        if (info == nullptr || info->kind != SoundInfo::Kind::Point)
        {
            return tsv::Fail(error, number, "no point sound " + s.sound);
        }
        s.thing = cells[1];
        if (s.thing.empty())
        {
            return tsv::Fail(error, number, "a source needs its thing");
        }
        if (!Metres(cells[2], s.inner) || !Metres(cells[3], s.outer) || s.outer < s.inner + kMinFalloff)
        {
            return tsv::Fail(error, number, "inner and outer are metres, outer at least 1 beyond inner");
        }
        s.without = !cells[4].empty() && cells[4][0] == '!';
        s.flag = cells[4].substr(s.without ? 1 : 0);
        if (!cells[4].empty() && !day::IsName(s.flag))
        {
            return tsv::Fail(error, number, "when is a flag, or ! and a flag");
        }
        rows.push_back(s);
        return true;
    }

    std::vector<Source> m_rows;
};

} // namespace dl::sound
