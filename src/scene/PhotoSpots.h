// PhotoSpots.h - the spots of the ten photos (docs/DESIGN.md 3.13): data/photos.tsv read and checked. A spot is where
// the photo was taken, where it looks, the moment it enters and the line on its back.
// Why a table beside the town file: a spot is moved by a hand's breadth many times until its picture is good, and a
// changed town file is a rebuild of some minutes. The map's words for the columns are in data/photos.tsv.
// Gaps:   a spot that is not placed yet has ? for its place; it is kept (its back is shown in the album) and can be
//         neither seen in the viewfinder nor entered.
// Plain C++, no Windows: tested without a window (tests/test_viewfinder.cpp).
// Space:  left-handed, +Y up; yaw 0 looks along +Z, a positive yaw turns toward +X (scene/Camera.h).
// UNITS:  metres; degrees in the file, radians here.
#pragma once

#include "scene/Camera.h"
#include "scene/Day.h"
#include "scene/Tsv.h"

#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <map>
#include <string>
#include <vector>

namespace dl::photo
{

struct Spot
{
    std::string id; ///< "N1" .. "E4"
    day::Moment moment = day::Moment::Noon;
    bool placed = false; ///< false: the map has no place for it yet, and the four numbers below mean nothing
    Vec3 stand{};        ///< UNITS: metres: the feet
    float yaw = 0.0f;    ///< UNITS: radians
    float pitch = 0.0f;  ///< UNITS: radians
    std::string place; ///< its name as written under the picture
    std::string back;
};

/// What the overlay calls the picture of photo `id` (render/OverlayBatch.h AddPicture): a texture of the game, no file.
inline std::string PictureName(const std::string& id)
{
    return "photo:" + id;
}

class PhotoSpots
{
  public:
    /// The spots, from the text of data/photos.tsv. On a fault: false, `error` names the line, and the spots of
    /// before are kept.
    bool Parse(const std::string& table, std::string& error)
    {
        std::vector<Spot> spots;
        const std::vector<std::string>& ids = day::Photos();
        const bool ok = tsv::EachRow(
            table,
            [&](const std::vector<std::string>& cells, int number)
            {
                if (cells.size() != 6)
                {
                    return tsv::Fail(error, number, "a photo has six columns: photo, moment, stand, look, place, back");
                }
                if (spots.size() >= ids.size() || cells[0] != ids[spots.size()])
                {
                    return tsv::Fail(error, number, "the photos stand in the order N1 .. N6, E1 .. E4, each once");
                }
                Spot s;
                s.id = cells[0];
                if (!day::MomentOf(cells[1], s.moment) || s.moment == day::Moment::Night)
                {
                    return tsv::Fail(error, number, "a photo's moment is noon or evening");
                }
                if (cells[2] != "?" || cells[3] != "?")
                {
                    std::vector<float> stand;
                    std::vector<float> look;
                    if (!Numbers(cells[2], 3, stand) || !Numbers(cells[3], 2, look))
                    {
                        return tsv::Fail(error, number, "a place is x y z and yaw pitch, or ? and ?");
                    }
                    if (std::fabs(look[1]) > 80.0f)
                    {
                        return tsv::Fail(error, number, "a photo looks at most 80 degrees up or down");
                    }
                    constexpr float kRadians = 0.017453293f;
                    s.placed = true;
                    s.stand = {stand[0], stand[1], stand[2]};
                    s.yaw = look[0] * kRadians;
                    s.pitch = look[1] * kRadians;
                }
                if (cells[4].empty())
                {
                    return tsv::Fail(error, number, "a photo has the name of its place");
                }
                s.place = cells[4];
                if (cells[5].empty())
                {
                    return tsv::Fail(error, number, "a photo has a line on its back");
                }
                s.back = cells[5];
                spots.push_back(s);
                return true;
            });
        if (!ok)
        {
            return false;
        }
        if (spots.size() != ids.size())
        {
            error = "the photo " + ids[spots.size()] + " has no row";
            return false;
        }
        m_spots = spots;
        return true;
    }

    /// The file at `path` read whole (Parse). False when it cannot be opened or has a fault.
    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    const std::vector<Spot>& All() const
    {
        return m_spots;
    }

    /// The spot of photo `id`; nullptr when there is none.
    const Spot* Find(const std::string& id) const
    {
        for (const Spot& s : m_spots)
        {
            if (s.id == id)
            {
                return &s;
            }
        }
        return nullptr;
    }

    /// The line on each photo's back, by id (scene/NotebookPages.h SetBacks).
    std::map<std::string, std::string> Backs() const
    {
        std::map<std::string, std::string> backs;
        for (const Spot& s : m_spots)
        {
            backs[s.id] = s.back;
        }
        return backs;
    }

    /// The name of each photo's place, by id (scene/NotebookPages.h SetPlaces).
    std::map<std::string, std::string> Places() const
    {
        std::map<std::string, std::string> places;
        for (const Spot& s : m_spots)
        {
            places[s.id] = s.place;
        }
        return places;
    }

  private:
    /// Exactly `count` finite numbers split by spaces.
    static bool Numbers(const std::string& cell, std::size_t count, std::vector<float>& out)
    {
        for (const std::string& word : tsv::Words(cell))
        {
            char* end = nullptr;
            const float value = std::strtof(word.c_str(), &end);
            if (end == word.c_str() || *end != '\0' || !std::isfinite(value))
            {
                return false;
            }
            out.push_back(value);
        }
        return out.size() == count;
    }

    std::vector<Spot> m_spots;
};

} // namespace dl::photo
