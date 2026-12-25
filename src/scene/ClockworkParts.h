// ClockworkParts.h - the moving parts of the lighthouse's clockwork as they are drawn: the crank with its ratchet wheel,
// the drum, the weight and the rope between the two (docs/DESIGN.md 7.13), from the rows of data/clockwork.tsv.
// AddDraw: two numbers move everything: the angle of the crank (0 with the handle at the top, clockwise as the winder sees
//          it) and how far the weight is up (0 .. 1). The drum turns by the rope it has taken: the way up / its radius.
// Rope:    pieces of one length in two tones hang on the weight and go in behind the drum, the last one cut there. WHY not
//          one stretched cylinder: its tones would grow with it. What is wound up lies in turns on the drum.
// A part is a unit shape, as those of the things (Things.h): no mesh and no matrix of its own.
// Plain C++, no Windows: tested without a window (tests/test_clockworkparts.cpp).
// UNITS: metres; degrees in the file, radians here.
#pragma once

#include "scene/Camera.h" // Vec3
#include "scene/SceneData.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <iterator>
#include <string>
#include <vector>

namespace dl::town
{

class ClockworkParts
{
  public:
    static constexpr float kSeenWithin = 16.0f; ///< UNITS: metres from the eye: the lamp room and its gallery

    /// On a fault: false, `error` names the line, and the parts of before are kept.
    bool Parse(const std::string& table, std::string& error)
    {
        ClockworkParts read;
        if (!tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                          { return read.Add(cells, number, error); }))
        {
            return false;
        }
        if (std::min({read.m_crank.radius, read.m_drum.radius, read.m_weight.radius, read.m_link}) <= 0.0f)
        {
            error = "the crank, the drum, the weight and the rope each need a row";
            return false;
        }
        *this = read;
        return true;
    }

    bool Load(const char* path, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, error);
    }

    /// The place on the axle of the handle, where its way round begins, at the angle `crank`.
    Vec3 HandleAt(float crank) const
    {
        return Placed(m_crank, {0.0f, m_crank.radius, 0.0f}, crank);
    }

    /// The upper end of the weight, where the rope is tied.
    Vec3 WeightAt(float share) const
    {
        return {m_weight.at.x, m_weight.at.y - (1.0f - std::clamp(share, 0.0f, 1.0f)) * m_weight.radius, m_weight.at.z};
    }

    /// Where the rope leaves the drum.
    Vec3 RopeFrom() const
    {
        return {m_drum.at.x, m_drum.at.y, m_drum.at.z - m_drum.radius};
    }

    /// The parts as they stand: `crank` in radians, `share` 0 .. 1. None from an `eye` that is too far, and none when the
    /// table has not room for all of them. Returns the new count.
    int AddDraw(float crank, float share, const Vec3& eye, scene::SceneObject* out, int count, int capacity) const
    {
        const float away = std::hypot(eye.x - m_crank.at.x, eye.y - m_crank.at.y, eye.z - m_crank.at.z);
        if (out == nullptr || count < 0 || m_link <= 0.0f || away > kSeenWithin)
        {
            return count;
        }
        const Vec3 tied = WeightAt(share);
        const Vec3 from = RopeFrom();
        const float wound = std::clamp(share, 0.0f, 1.0f) * m_weight.radius / m_drum.radius; // the angle of the drum
        const float turns = wound / (2.0f * kPi);
        // WHY the small part taken off: a rope of whole pieces must not get one of no length from a rounding
        const int pieces = static_cast<int>(std::ceil((from.y - tied.y) / m_link - 1.0e-3f));
        const int laid = 1 + static_cast<int>(std::ceil(turns)); // the first turn never leaves the drum
        const std::size_t made = m_crank.parts.size() + m_drum.parts.size() + m_weight.parts.size();
        if (count + static_cast<int>(made) + pieces + laid > capacity)
        {
            return count;
        }
        count = AddBody(m_crank, m_crank.at, crank, out, count);
        count = AddBody(m_drum, m_drum.at, wound, out, count);
        count = AddBody(m_weight, tied, 0.0f, out, count);

        for (int i = 0; i < pieces; ++i)
        {
            const float low = tied.y + static_cast<float>(i) * m_link;
            const float high = i + 1 < pieces ? low + m_link : from.y;
            const Part piece{Shape::Bar, {}, {m_across, high - low, m_across}, m_tones[i % 2], 0.0f};
            out[count++] = Object({from.x, 0.5f * (low + high), from.z}, 0.0f, piece, 0.0f);
        }
        for (int i = 0; i < laid; ++i)
        {
            // a turn comes up out of its groove while it is laid
            const float grown = i == 0 ? 1.0f : std::clamp(turns - static_cast<float>(i - 1), 0.0f, 1.0f);
            const float wide = 2.0f * (m_drum.radius - m_across + 1.5f * m_across * grown);
            const Vec3 at{-kPitch * static_cast<float>(i), 0.0f, 0.0f};
            const Part turn{Shape::Rod, at, {m_across, wide, wide}, m_tones[i % 2], 0.0f};
            out[count++] = Object(m_drum.at, m_drum.yaw, turn, 0.0f);
        }
        return count;
    }

  private:
    static constexpr float kPi = 3.14159265f;
    static constexpr float kPitch = 0.028f; ///< UNITS: metres from one groove of the drum to the next (its ridges in the table)

    enum class Shape
    {
        Box,
        Bar,
        Rod,
        Ball,
        Eye
    };
    struct Part
    {
        Shape shape = Shape::Box;
        Vec3 at{};
        Vec3 size{};
        Vec3 colour{};
        float round = 0.0f; ///< its own place round the axle (COUNT)
    };
    struct Body
    {
        Vec3 at{};
        float yaw = 0.0f;
        float radius = 0.0f; ///< of the handle's way; of the rope on the drum; of the weight, which slides: its way
        std::vector<Part> parts;
    };
    Body m_crank;
    Body m_drum;
    Body m_weight;
    float m_across = 0.0f; ///< the rope
    float m_link = 0.0f;
    Vec3 m_tones[2]{};

    /// `p` of a body in the world: tilted round x by `angle`, then turned by the yaw, as the renderer does with a SceneObject.
    static Vec3 Placed(const Vec3& origin, float yaw, const Vec3& p, float angle)
    {
        const float y = p.y * std::cos(angle) - p.z * std::sin(angle);
        const float z = p.y * std::sin(angle) + p.z * std::cos(angle);
        return {origin.x + p.x * std::cos(yaw) + z * std::sin(yaw), origin.y + y,
                origin.z - p.x * std::sin(yaw) + z * std::cos(yaw)};
    }
    static Vec3 Placed(const Body& body, const Vec3& p, float angle)
    {
        return Placed(body.at, body.yaw, p, angle);
    }

    static int AddBody(const Body& body, const Vec3& at, float angle, scene::SceneObject* out, int count)
    {
        for (const Part& p : body.parts)
        {
            out[count++] = Object(at, body.yaw, p, angle);
        }
        return count;
    }

    static scene::SceneObject Object(const Vec3& origin, float yaw, const Part& part, float angle)
    {
        const Vec3 at = Placed(origin, yaw, part.at, angle + part.round);
        const bool along = part.shape == Shape::Rod || part.shape == Shape::Eye; // round shapes stand on y: laid along the axle
        Vec3 size = along ? Vec3{part.size.z, part.size.x, part.size.y} : part.size;
        scene::SceneObject o{};
        o.shape = scene::ShapeKind::Cylinder;
        if (part.shape == Shape::Box)
        {
            o.shape = scene::ShapeKind::Cube;
        }
        else if (part.shape == Shape::Ball)
        {
            o.shape = scene::ShapeKind::Sphere;
        }
        else if (part.shape == Shape::Eye)
        {
            constexpr float kWide = 2.0f * (scene::kTorusMajor + scene::kTorusMinor);
            o.shape = scene::ShapeKind::Torus;
            size = {size.x / kWide, size.y / (2.0f * scene::kTorusMinor), size.z / kWide};
        }
        o.position[0] = at.x;
        o.position[1] = at.y;
        o.position[2] = at.z;
        o.scale[0] = size.x;
        o.scale[1] = size.y;
        o.scale[2] = size.z;
        o.tilt = along ? 0.5f * kPi : angle + part.round;
        o.yaw = yaw + (along ? 0.5f * kPi : 0.0f);
        o.colorSrgb[0] = part.colour.x;
        o.colorSrgb[1] = part.colour.y;
        o.colorSrgb[2] = part.colour.z;
        o.shineStrength = 0.25f;
        o.shininess = 24.0f;
        return o;
    }

    static bool Three(const std::string& cell, Vec3& v)
    {
        float n[3]{};
        const bool ok = tsv::Numbers(cell, 3, n);
        v = {n[0], n[1], n[2]};
        return ok;
    }

    bool Add(const std::vector<std::string>& c, int number, std::string& error)
    {
        if (c[0] == "hold" || c[0] == "climb")
        {
            return true; // for the motions
        }
        const std::string name = c.size() > 1 ? c[1] : "";
        Body* body = name == "crank" ? &m_crank : name == "drum" ? &m_drum : name == "weight" ? &m_weight : nullptr;
        if (body != nullptr && c[0] == "move" && c.size() == 6)
        {
            float degrees = 0.0f;
            const bool ok = c[2] == (body == &m_weight ? "slide" : "turn") && Three(c[3], body->at) &&
                            tsv::Numbers(c[4], 1, &degrees) && tsv::Numbers(c[5], 1, &body->radius);
            body->yaw = degrees * kPi / 180.0f;
            return ok || tsv::Fail(error, number, "a move is turn or slide, x y z, a yaw, and a radius or a way");
        }
        if (body != nullptr && c[0] == "part" && c.size() == 7)
        {
            constexpr const char* kNames[] = {"box", "bar", "rod", "ball", "eye"};
            const auto* const found = std::find(std::begin(kNames), std::end(kNames), c[2]);
            Part part;
            float copies = 0.0f;
            if (found == std::end(kNames) || !Three(c[3], part.at) || !Three(c[4], part.size) || !Three(c[5], part.colour) ||
                !tsv::Numbers(c[6], 1, &copies) || copies < 1.0f || copies > 32.0f)
            {
                return tsv::Fail(error, number, "a part is a shape, its middle, its size, its colour and a count of 1 to 32");
            }
            part.shape = static_cast<Shape>(found - kNames);
            const int many = static_cast<int>(copies);
            for (int i = 0; i < many; ++i)
            {
                part.round = 2.0f * kPi * static_cast<float>(i) / static_cast<float>(many);
                body->parts.push_back(part);
            }
            return true;
        }
        if (body == &m_weight && c[0] == "rope" && c.size() == 7 && c[2] == "drum" && tsv::Numbers(c[3], 1, &m_across) &&
            tsv::Numbers(c[4], 1, &m_link) && Three(c[5], m_tones[0]) && Three(c[6], m_tones[1]))
        {
            return true;
        }
        return tsv::Fail(error, number, "a row is a move, part, rope, hold or climb of the crank, the drum or the weight");
    }
};

} // namespace dl::town
