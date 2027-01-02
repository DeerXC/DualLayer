// TownFile.h - TownData reads data/town.dlt (scene/Town.h): Load and Parse, a Parse* for each section in the order of
// the file, and the Reader of the bytes that refuses a file cut short. Part of scene/Town.h, which includes
// it at its end; the doc comments are on the declarations in the class. The Parse* templates name their parameter
// R here: outside the class the name Reader means the member struct, and the definition would not match its
// declaration (MSVC C2244).
#pragma once

#include "scene/Town.h"

#include <cstring>
#include <fstream>
#include <string>
#include <vector>

namespace dl::town
{

struct TownData::Reader
{
    const unsigned char* data;
    std::size_t size;
    std::size_t at = 0;

    bool Bytes(void* out, std::size_t n)
    {
        if (size - at < n)
        {
            return false;
        }
        std::memcpy(out, data + at, n);
        at += n;
        return true;
    }
    bool U8(std::uint8_t& v)
    {
        return Bytes(&v, 1);
    }
    bool U16(std::uint16_t& v)
    {
        unsigned char b[2];
        if (!Bytes(b, 2))
        {
            return false;
        }
        v = static_cast<std::uint16_t>(b[0] | (b[1] << 8));
        return true;
    }
    bool U32(std::uint32_t& v)
    {
        unsigned char b[4];
        if (!Bytes(b, 4))
        {
            return false;
        }
        v = static_cast<std::uint32_t>(b[0]) | (static_cast<std::uint32_t>(b[1]) << 8) |
            (static_cast<std::uint32_t>(b[2]) << 16) | (static_cast<std::uint32_t>(b[3]) << 24);
        return true;
    }
    /// UNITS: metres for a place. WHY a limit: one flipped bit makes a corner lie 10^30 m away, and the grid of the solids over it asks for more memory than there is.
    static constexpr float kLargest = 10000.0f;

    /// False as well for a number that is not one, or that no town has.
    bool F32(float& v)
    {
        std::uint32_t u = 0;
        if (!U32(u))
        {
            return false;
        }
        std::memcpy(&v, &u, 4); // WHY memcpy: the bits of a little-endian float32, without breaking aliasing
        return std::isfinite(v) && std::fabs(v) <= kLargest;
    }
    bool Floats(float* v, int n)
    {
        for (int i = 0; i < n; ++i)
        {
            if (!F32(v[i]))
            {
                return false;
            }
        }
        return true;
    }
    bool Name(std::string& s)
    {
        std::uint8_t n = 0;
        if (!U8(n) || size - at < n)
        {
            return false;
        }
        s.assign(reinterpret_cast<const char*>(data + at), n);
        at += n;
        return true;
    }
    std::size_t Left() const
    {
        return size - at;
    }
};

inline bool TownData::Load(const char* path, std::string& error)
{
    std::ifstream in(path, std::ios::binary);
    if (!in)
    {
        error = std::string("cannot open ") + path + " (make it with: python tools/dlmap.py build)";
        return false;
    }
    // WHY one read and not an iterator over the stream: the town file is tens of megabytes, and a Debug build of the standard
    // library checks every step of an iterator (seconds at the start of the game)
    in.seekg(0, std::ios::end);
    const std::streamoff size = in.tellg();
    in.seekg(0, std::ios::beg);
    if (size < 0 || !in)
    {
        error = std::string("cannot read ") + path;
        return false;
    }
    std::vector<unsigned char> bytes(static_cast<std::size_t>(size));
    if (size > 0 && !in.read(reinterpret_cast<char*>(bytes.data()), size))
    {
        error = std::string("cannot read ") + path;
        return false;
    }
    return Parse(bytes.data(), bytes.size(), error);
}

inline bool TownData::Parse(const unsigned char* data, std::size_t size, std::string& error)
{
    *this = TownData{};
    Reader r{data, size};
    char magic[8] = {};
    if (!r.Bytes(magic, 8) || std::memcmp(magic, "DLTOWN\0\0", 8) != 0)
    {
        error = "not a town file";
        return false;
    }
    std::uint32_t version = 0;
    if (!r.U32(version) || version != kVersion)
    {
        error = "a town file of another version (export it again)";
        return false;
    }
    std::uint8_t start = 0;
    bool ok = r.F32(sea) && r.F32(spawn.x) && r.F32(spawn.y) && r.F32(spawn.z) && r.F32(spawnYaw) &&
              r.F32(spawnPitch) && r.U8(start) && start <= 1;
    startState = start;
    ok = ok && ParseMaterials(r) && ParsePlaces(r) && ParseStreets(r) && ParsePolygons(r) && ParseThings(r) &&
         ParseLamps(r) && ParsePlan(r) && ParseArt(r) && ParseShots(r) && ParseGround(r) && ParseShore(r) &&
         ParseRules(r) && ParsePlants(r) && ParseGrass(r) && ParseAfloat(r) && ParseHangs(r) && ParseRooms(r) && NamesResolve();
    if (!ok)
    {
        error = "the town file is cut short or damaged";
        *this = TownData{};
        return false;
    }
    if (r.Left() != 0)
    {
        error = "the town file has bytes after its end";
        *this = TownData{};
        return false;
    }
    return true;
}

inline bool TownData::ParseMaterials(Reader& r)
{
    // WHY a limit: a damaged count must not make a table of millions. An index has 16 bits, and a material costs no draw call (its colours lie in the vertices), so the
    // number is free to grow; tools/map/dlt.py MAX_MATERIALS is the same one
    constexpr std::uint32_t kMaxMaterials = 4095;
    std::uint32_t n = 0;
    bool ok = r.U32(n) && n <= kMaxMaterials;
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        Material m;
        std::uint8_t shinesA = 0;
        std::uint8_t shinesB = 0;
        ok = r.Name(m.name) && r.Floats(m.a, 3) && r.Floats(m.b, 3) && r.U8(shinesA) && r.U8(shinesB);
        m.shinesA = shinesA != 0;
        m.shinesB = shinesB != 0;
        materials.push_back(m);
    }
    return ok;
}

inline bool TownData::ParsePlaces(Reader& r)
{
    std::uint32_t n = 0;
    bool ok = r.U32(n) && n < 1024u;
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        Place p;
        ok = r.Name(p.name) && r.F32(p.at.x) && r.F32(p.at.y) && r.F32(p.at.z);
        places.push_back(p);
    }
    return ok;
}

inline bool TownData::ParseStreets(Reader& r)
{
    std::uint32_t n = 0;
    bool ok = r.U32(n) && n < 1024u;
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        Street st;
        std::uint16_t points = 0;
        ok = r.Name(st.name) && r.U8(st.kind) && r.F32(st.width) && r.U16(points) && points >= 2;
        for (std::uint16_t k = 0; ok && k < points; ++k)
        {
            Vec3 v{};
            ok = r.F32(v.x) && r.F32(v.y) && r.F32(v.z);
            st.line.push_back(v);
        }
        streets.push_back(st);
    }
    return ok;
}

inline bool TownData::ParsePolygons(Reader& r)
{
    std::uint32_t n = 0;
    bool ok = r.U32(n) && n < 4000000u;
    polygons.reserve(ok ? n : 0u);
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        Polygon p;
        std::uint8_t kind = 0;
        ok = r.U8(p.states) && r.U8(kind) && r.U16(p.material) && r.U8(p.count) && kind <= static_cast<std::uint8_t>(Kind::Shell) &&
             scene::IsPolygonMask(p.states) && p.count >= 3 && p.material < materials.size();
        p.kind = static_cast<Kind>(kind);
        p.first = static_cast<std::uint32_t>(vertices.size());
        for (int k = 0; ok && k < p.count; ++k)
        {
            Vec3 v{};
            ok = r.F32(v.x) && r.F32(v.y) && r.F32(v.z);
            vertices.push_back(v);
        }
        if (ok && p.kind == Kind::Water)
        {
            waters.push_back(static_cast<std::uint32_t>(polygons.size()));
        }
        polygons.push_back(p);
    }
    return ok;
}

inline bool TownData::ParseThings(Reader& r)
{
    std::uint32_t n = 0;
    bool ok = r.U32(n) && n < 64u;
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        ThingDef t;
        std::uint16_t boxes = 0;
        std::uint8_t verb = 0;
        ok = r.Name(t.name) && r.U8(verb) && verb < kVerbCount && r.Name(t.item) && r.Name(t.after) &&
             r.Name(t.text) && r.Name(t.label) && !t.label.empty() && r.F32(t.handle.x) && r.F32(t.handle.y) &&
             r.F32(t.handle.z) && r.U16(boxes) && boxes >= 1;
        t.verb = static_cast<Verb>(verb);
        ok = ok && ((t.verb != Verb::Take && t.verb != Verb::Give) || !t.item.empty()); // both name what the hands hold
        for (std::uint16_t k = 0; ok && k < boxes; ++k)
        {
            ThingBox b;
            ok = r.U8(b.state) && r.U8(b.states) && r.U16(b.material) && r.F32(b.centre.x) && r.F32(b.centre.y) &&
                 r.F32(b.centre.z) && r.F32(b.half.x) && r.F32(b.half.y) && r.F32(b.half.z) && r.F32(b.yaw) &&
                 b.state <= 1 && b.states >= 1 && b.states <= scene::kAllStates && b.material < materials.size() &&
                 b.half.x > 0.0f && b.half.y > 0.0f && b.half.z > 0.0f && ReadParts(r, b.parts);
            t.boxes.push_back(b);
        }
        things.push_back(t);
    }
    return ok;
}

inline bool TownData::ParseLamps(Reader& r)
{
    std::uint32_t n = 0;
    bool ok = r.U32(n) && n < 4096u;
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        Lamp lamp;
        ok = r.F32(lamp.at.x) && r.F32(lamp.at.y) && r.F32(lamp.at.z) && r.F32(lamp.range) &&
             r.Floats(lamp.color, 3) && r.F32(lamp.intensity) && r.F32(lamp.flicker) && r.U8(lamp.states) && r.U8(lamp.room) && lamp.room <= 1 &&
             lamp.range > 0.0f && lamp.intensity >= 0.0f && lamp.states >= 1 && lamp.states <= scene::kAllStates;
        lamps.push_back(lamp);
    }
    std::uint8_t windows = 0;
    ok = ok && r.U8(windows) && windows <= kMaxSunWindows;
    for (int i = 0; ok && i < windows; ++i)
    {
        SunWindow w;
        ok = r.F32(w.at.x) && r.F32(w.at.y) && r.F32(w.at.z) && r.F32(w.high) && r.F32(w.along.x) && r.F32(w.along.y) && r.F32(w.along.z) && r.F32(w.depth) &&
             w.high > 0.0f && w.depth > 0.0f && std::hypot(w.along.x, w.along.z) > 0.1f;
        sunWindows.push_back(w);
    }
    std::uint8_t shading = 0;
    ok = ok && r.U8(shading) && shading <= kMaxSunThings;
    for (int i = 0; ok && i < shading; ++i)
    {
        SunThing b;
        ok = r.F32(b.low.x) && r.F32(b.low.y) && r.F32(b.low.z) && r.F32(b.high.x) && r.F32(b.high.y) && r.F32(b.high.z) && b.low.x < b.high.x &&
             b.low.y < b.high.y && b.low.z < b.high.z;
        sunThings.push_back(b);
    }
    return ok;
}

inline bool TownData::ParsePlan(Reader& r)
{
    std::uint16_t nx = 0;
    std::uint16_t nz = 0;
    bool ok = r.F32(plan.cell) && r.F32(plan.x0) && r.F32(plan.z0) && r.U16(nx) && r.U16(nz) && plan.cell > 0.0f &&
              nx > 0 && nz > 0 && nx <= 1024 && nz <= 1024;
    if (!ok)
    {
        return false;
    }
    plan.nx = nx;
    plan.nz = nz;
    const std::size_t cells = static_cast<std::size_t>(nx) * static_cast<std::size_t>(nz);
    plan.sheet.resize(cells);
    ok = r.Bytes(plan.sheet.data(), cells);
    for (std::size_t k = 0; ok && k < cells; ++k)
    {
        ok = plan.sheet[k] < kPlanClassCount;
    }
    return ok;
}

inline bool TownData::NamesResolve() const
{
    for (const ThingDef& t : things)
    {
        bool found = t.after.empty();
        const std::string after = t.after.substr(!t.after.empty() && t.after[0] == '!' ? 1u : 0u);
        for (const ThingDef& u : things)
        {
            found = found || u.name == after;
        }
        if (!found)
        {
            return false;
        }
    }
    return true;
}

template <class R>
bool TownData::ReadParts(R& r, std::vector<ThingPart>& parts)
{
    std::uint8_t n = 0;
    bool ok = r.U8(n) && n <= kMaxParts;
    for (std::uint8_t q = 0; ok && q < n; ++q)
    {
        ThingPart p;
        ok = r.U8(p.shape) && r.F32(p.at.x) && r.F32(p.at.y) && r.F32(p.at.z) && r.F32(p.size.x) && r.F32(p.size.y) &&
             r.F32(p.size.z) && r.F32(p.yaw) && r.F32(p.tilt) && r.Floats(p.colour, 3) && r.F32(p.glow) &&
             p.size.x > 0.0f && p.size.y > 0.0f && p.size.z > 0.0f;
        parts.push_back(p);
    }
    return ok;
}

template <class R>
bool TownData::ParseArt(R& r)
{
    constexpr std::uint32_t kMaxVertices = 1u << 20;
    std::uint32_t n = 0;
    bool ok = r.U32(n) && n < 4096u;
    art.reserve(ok ? n : 0u);
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        ArtMesh m;
        std::uint32_t nv = 0;
        ok = r.U8(m.states) && r.U8(m.flags) && r.U16(m.material) && r.U32(nv) && scene::IsPolygonMask(m.states) &&
             (m.flags & ~(ArtMesh::kBothSides | ArtMesh::kMapped)) == 0 && m.material < materials.size() &&
             !(scene::IsSwitched(m.states) && IsGlass(materials[m.material])) && nv >= 3 && nv <= kMaxVertices && r.Left() >= static_cast<std::size_t>(nv) * 32u;
        m.vertices.resize(ok ? nv : 0u);
        for (ArtVertex& v : m.vertices)
        {
            ok = ok && r.F32(v.position.x) && r.F32(v.position.y) && r.F32(v.position.z) && r.F32(v.normal.x) &&
                 r.F32(v.normal.y) && r.F32(v.normal.z) && r.Floats(v.uv, 2) && v.uv[0] >= 0.0f && v.uv[0] <= 1.0f &&
                 v.uv[1] >= 0.0f && v.uv[1] <= 1.0f;
        }
        std::uint32_t ni = 0;
        ok = ok && r.U32(ni) && ni > 0 && ni % 3 == 0 && ni <= 3u * kMaxVertices &&
             r.Left() >= static_cast<std::size_t>(ni) * 4u;
        m.indices.resize(ok ? ni : 0u);
        for (std::uint32_t& index : m.indices)
        {
            ok = ok && r.U32(index) && index < nv;
        }
        art.push_back(std::move(m));
    }
    return ok;
}

template <class R>
bool TownData::ParseShots(R& r)
{
    std::uint32_t n = 0;
    bool ok = r.U32(n) && n < 64u;
    shots.reserve(ok ? n : 0u);
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        Shot s;
        ok = r.Name(s.name) && r.F32(s.eye.x) && r.F32(s.eye.y) && r.F32(s.eye.z) && r.F32(s.at.x) && r.F32(s.at.y) &&
             r.F32(s.at.z);
        const float dx = s.at.x - s.eye.x;
        const float dy = s.at.y - s.eye.y;
        const float dz = s.at.z - s.eye.z;
        ok = ok && dx * dx + dy * dy + dz * dz >= 1.0f;
        shots.push_back(s);
    }
    return ok;
}

template <class R>
bool TownData::ParseGround(R& r)
{
    std::uint16_t nx = 0;
    std::uint16_t nz = 0;
    std::uint8_t count = 0;
    bool ok = r.F32(ground.texel) && r.F32(ground.x0) && r.F32(ground.z0) && r.U16(nx) && r.U16(nz) && r.U8(count);
    const bool none = count == 0 && nx == 0 && nz == 0;
    ok = ok && (none || (count == kGroundKinds && nx > 0 && nz > 0 && nx <= 2048 && nz <= 2048 && ground.texel > 0.0f));
    // in the file's order: the colour before the storm and in the storm night of each kind, then of the grass high and of the scrub; then the six
    // numbers of the slow variation and of the brush
    float numbers[6 * kGroundColours + 6] = {};
    ok = ok && r.Floats(numbers, none ? 18 : 6 * kGroundColours + 6);
    if (!ok || none)
    {
        ground = GroundMap{};
        return ok;
    }
    const float* at = numbers;
    for (int k = 0; k < kGroundColours; ++k, at += 6)
    {
        std::memcpy(ground.colour[0][k], at, sizeof(float) * 3);
        std::memcpy(ground.colour[1][k], at + 3, sizeof(float) * 3);
    }
    ground.greyFrom = at[0];
    ground.greyTo = at[1];
    ground.scrubSize = at[2];
    ground.scrubShare = at[3];
    ground.brushWave = at[4];
    ground.blend = at[5];
    ground.nx = nx;
    ground.nz = nz;
    ground.texels.resize(2u * static_cast<std::size_t>(nx) * nz);
    ok = r.Bytes(ground.texels.data(), ground.texels.size());
    for (std::size_t i = 0; ok && i < ground.texels.size(); i += 2)
    {
        ok = ground.texels[i] < kGroundKinds; // (the brush, the second byte, may be any number of centimetres)
    }
    return ok;
}

template <class R>
bool TownData::ParseShore(R& r)
{
    std::uint16_t nx = 0;
    std::uint16_t nz = 0;
    bool ok = r.F32(shore.texel) && r.F32(shore.x0) && r.F32(shore.z0) && r.F32(shore.step) && r.U16(nx) && r.U16(nz);
    if (ok && nx == 0 && nz == 0)
    {
        shore = ShoreMap{};
        return true;
    }
    ok = ok && shore.texel > 0.0f && shore.step > 0.0f && nx > 0 && nz > 0 && nx <= 2048 && nz <= 2048;
    if (!ok)
    {
        return false;
    }
    shore.nx = nx;
    shore.nz = nz;
    shore.distances.resize(static_cast<std::size_t>(nx) * nz);
    return r.Bytes(shore.distances.data(), shore.distances.size());
}

template <class R>
bool TownData::ParsePlants(R& r)
{
    constexpr std::uint32_t kMaxVertices = 1u << 20;
    constexpr std::size_t kPlantRow = offsetof(PlantVertex, middle); // the bytes of a corner in the file
    std::uint8_t models = 0;
    bool ok = r.U8(models) && models < 64;
    for (int i = 0; ok && i < models; ++i)
    {
        PlantModel m;
        std::uint32_t nv = 0;
        std::uint8_t tied = 0;
        std::uint8_t pale = 0;
        ok = r.Name(m.name) && r.U16(m.wood) && r.U8(tied) && tied < 2 && r.U8(pale) && r.U32(nv) && m.wood < materials.size() && nv >= 3 && nv <= kMaxVertices &&
             r.Left() >= static_cast<std::size_t>(nv) * kPlantRow;
        m.tied = tied != 0;
        m.pale = static_cast<float>(pale) / 255.0f;
        m.vertices.resize(ok ? nv : 0u);
        for (PlantVertex& v : m.vertices)
        {
            float row[10] = {}; // the first ten numbers of a PlantVertex, in its order
            ok = ok && r.Floats(row, 10);
            std::memcpy(static_cast<void*>(&v), row, kPlantRow);
        }
        std::uint32_t solid = 0;
        std::uint32_t triangles = 0;
        ok = ok && r.U32(solid) && r.U32(triangles) && triangles > 0 && triangles <= kMaxVertices && solid <= triangles &&
             r.Left() >= static_cast<std::size_t>(triangles) * 12u;
        m.solidIndices = solid * 3u;
        m.indices.resize(ok ? triangles * 3u : 0u);
        for (std::uint32_t& index : m.indices)
        {
            ok = ok && r.U32(index) && index < nv;
        }
        ok = ok && GiveCards(m.vertices, m.indices, m.solidIndices);
        plantModels.push_back(std::move(m));
    }
    std::uint32_t n = 0;
    ok = ok && r.U32(n) && n < 65536u;
    plants.reserve(ok ? n : 0u);
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        Plant p;
        float at[5] = {}; // the foot, the turn, the size
        ok = r.U8(p.model) && r.U8(p.states) && r.U16(p.material) && r.U16(p.petals) && r.Floats(at, 5) && p.model < plantModels.size() &&
             p.states >= 1 && p.states <= scene::kAllStates && p.material < materials.size() && p.petals < materials.size() && at[4] > 0.0f && at[4] < 100.0f;
        p.foot = {at[0], at[1], at[2]};
        p.yaw = at[3];
        p.size = at[4];
        plants.push_back(p);
    }
    return ok;
}

template <class R>
bool TownData::ParseGrass(R& r)
{
    std::uint32_t squares = 0;
    std::uint32_t tufts = 0;
    bool ok = r.U32(squares) && r.U32(tufts) && squares < 4096u && tufts < 65536u && r.Left() >= static_cast<std::size_t>(squares) * 4 + static_cast<std::size_t>(tufts) * sizeof(GrassTuft);
    grass.squares.resize(ok ? squares : 0u);
    std::uint64_t sum = 0;
    for (std::uint32_t& count : grass.squares)
    {
        ok = ok && r.U32(count);
        sum += count;
    }
    ok = ok && sum == tufts;
    grass.tufts.resize(ok ? tufts : 0u);
    ok = ok && r.Bytes(grass.tufts.data(), grass.tufts.size() * sizeof(GrassTuft));
    std::size_t next = 0;
    for (std::uint32_t k = 0; ok && k < squares; ++k)
    {
        for (std::uint32_t i = 0; i < grass.squares[k]; ++i, ++next)
        {
            const GrassTuft& t = grass.tufts[next];
            ok = ok && std::isfinite(t.foot[0]) && std::isfinite(t.foot[1]) && std::isfinite(t.foot[2]) && t.height > 0.0f && t.height <= 1.0f &&
                 (i == 0 || grass.tufts[next - 1].order <= t.order);
        }
    }
    return ok;
}

template <class R>
bool TownData::ParseAfloat(R& r)
{
    std::uint32_t n = 0;
    bool ok = r.U32(n) && n < 64u;
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        Afloat a;
        ok = r.F32(a.x) && r.F32(a.z) && r.U32(a.first) && r.U32(a.count) && r.F32(a.share) && r.Floats(a.from, 2) && r.Floats(a.to, 2) &&
             std::fabs(a.x) < 0.5f * std::fabs(kRidesFrom) && std::isfinite(a.z) && a.share >= 0.0f && a.share <= 1.0f && std::isfinite(a.from[0]) &&
             std::isfinite(a.from[1]) && std::isfinite(a.to[0]) && std::isfinite(a.to[1]) &&
             a.first <= polygons.size() && a.count <= polygons.size() - a.first;
        afloat.push_back(a);
    }
    return ok;
}

template <class R>
bool TownData::ParseHangs(R& r)
{
    std::uint32_t n = 0;
    bool ok = r.U32(n) && n <= polygons.size();
    hangs.reserve(ok ? n : 0u);
    for (std::uint32_t i = 0; ok && i < n; ++i)
    {
        Hanging h;
        ok = r.U32(h.polygon) && r.U8(h.kind) && r.F32(h.way) && r.Floats(h.free, 3) && std::isfinite(h.way) && h.kind >= 1 && h.kind <= 24 &&
             h.polygon < polygons.size() && polygons[h.polygon].count == 3 && (hangs.empty() || hangs.back().polygon < h.polygon);
        for (const float free : h.free)
        {
            ok = ok && free >= 0.0f && free < 20.0f;
        }
        hangs.push_back(h);
    }
    return ok;
}

template <class R>
bool TownData::ParseRooms(R& r)
{
    std::uint8_t n = 0;
    bool ok = r.U8(n) && n < 64;
    for (int i = 0; ok && i < n; ++i)
    {
        Room room;
        ok = r.Name(room.name) && r.U8(room.round) && room.round <= 1 && r.F32(room.x0) && r.F32(room.z0) && r.F32(room.x1) && r.F32(room.z1) && r.F32(room.floor) &&
             r.F32(room.high) && room.x0 < room.x1 && room.z0 < room.z1 && room.high > 0.0f;
        rooms.push_back(room);
    }
    return ok;
}

template <class R>
bool TownData::ParseRules(R& r)
{
    // the three lists of names in the file's order, each with its limit
    std::vector<std::string>* lists[3] = {&rules.things, &rules.facts, &rules.results};
    const std::size_t limits[3] = {63, ledger::kMaxFacts, 63};
    bool ok = true;
    for (int k = 0; ok && k < 3; ++k)
    {
        std::uint8_t n = 0;
        ok = r.U8(n) && n <= limits[k];
        lists[k]->resize(ok ? n : 0u);
        for (std::string& name : *lists[k])
        {
            ok = ok && r.Name(name);
        }
    }
    std::uint16_t n = 0;
    ok = ok && r.U16(n) && n < 256u;
    const unsigned named = (1u << rules.facts.size()) - 1u; // the bits of the facts the table names
    rules.rules.reserve(ok ? n : 0u);
    for (std::uint16_t i = 0; ok && i < n; ++i)
    {
        std::uint8_t thing = 0;
        std::uint8_t need = 0;
        std::uint8_t forbid = 0;
        std::uint8_t result = 0;
        ok = r.U8(thing) && r.U8(need) && r.U8(forbid) && r.U8(result) && thing < rules.things.size() &&
             result < rules.results.size() && ((need | forbid) & ~named) == 0;
        rules.rules.push_back(ledger::Rule{thing, need, forbid, result});
    }
    return ok;
}

} // namespace dl::town
