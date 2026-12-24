// test_photo.cpp - the live photos without a GPU: the queue of the photos to draw again (src/scene/PhotoQueue.h), the
// numbers of their grade (src/render/PhotoLook.h) and the look of an instant photo (shaders/photo.hlsli, as C++
// through tests/hlsl_shim.h). The pass on the GPU is checked by the game's --photo-test.
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_photo.cpp src/core/Config.cpp -o test_photo
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only photo
// What is checked:
//   1. the key of a state: equal texts equal, one letter apart different, the empty text FNV-1a's start
//   2. the queue: every photo waits at the start and is drawn one a frame in order; nothing waits when nothing
//      changed; a changed photo waits, in the order of the changes; the one on the screen first; a key back to the
//      drawn one ends the wait; a photo changed twice waits once; a state changed between the drawing and Drawn
//      keeps it waiting; a list of another length starts over; Drawn of a photo that does not wait, or of no photo,
//      changes nothing
//   3. the numbers: [photo] read and held to its ranges, the defaults those of config/default.ini; the registers taken
//      from the first half of a grade, the screen's vignette 0, its dither kept; a photo graded by its own moment's
//      set as the screen grades that moment; cbuffer Photo two
//      fields, grade[2] then look, and no field of any other type between or after them; photo.hlsl and post.hlsl
//      grade and dither through shaders/grade.hlsli
//   4. the look: with every amount at 0 a colour stays as it is; black prints the lift, also in a corner; saturation 0
//      gives grey; a light grey turns warm and a dark one cool, a mid grey keeps its hue; a corner loses the vignette's
//      part; nothing leaves 0 .. 1
// Returns 1 when a check fails.

#include "check.h"
#include "core/Config.h"
#include "render/PhotoLook.h"
#include "scene/PhotoQueue.h"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

#include "hlsl_shim.h"

#include "../shaders/photo.hlsli"

#include "hlsl_shim_end.h"

namespace
{

using dl::photo::PhotoQueue;
using dl::photo::StateKey;

bool Near(float a, float b, float tolerance = 1.0e-5f)
{
    return std::fabs(a - b) <= tolerance;
}

/// The fields of cbuffer Photo in `hlsl`, in their order, each as written with its comment left out and its spaces
/// made one ("float4 look"); empty when there is no cbuffer Photo.
std::vector<std::string> PhotoFields(const std::string& hlsl)
{
    std::vector<std::string> fields;
    const std::size_t open = hlsl.find('{', hlsl.find("cbuffer Photo"));
    const std::size_t close = hlsl.find("};", open);
    if (hlsl.find("cbuffer Photo") == std::string::npos || open == std::string::npos || close == std::string::npos)
    {
        return fields;
    }
    std::istringstream body(hlsl.substr(open + 1, close - open - 1));
    std::string code; // the body without its comments
    std::string line;
    while (std::getline(body, line))
    {
        code += line.substr(0, line.find("//")) + " ";
    }
    std::istringstream statements(code);
    std::string statement;
    while (std::getline(statements, statement, ';'))
    {
        std::istringstream words(statement);
        std::string word;
        std::string field;
        while (words >> word)
        {
            field += (field.empty() ? "" : " ") + word;
        }
        if (!field.empty())
        {
            fields.push_back(field);
        }
    }
    return fields;
}

void TestKey()
{
    CHECK(StateKey("noon|bunting=pole") == StateKey("noon|bunting=pole"));
    CHECK(StateKey("noon|bunting=pole") != StateKey("noon|bunting=pale"));
    CHECK(StateKey("") == 14695981039346656037ull);
}

void TestQueue()
{
    PhotoQueue q(10);
    std::vector<std::uint64_t> keys(10, 1);
    q.Update(keys);
    // the first drawing: one a frame, in order
    bool inOrder = true;
    for (int frame = 0; frame < 10; ++frame)
    {
        const int next = q.Next();
        inOrder = inOrder && next == frame;
        if (next >= 0)
        {
            q.Drawn(next, keys[static_cast<std::size_t>(next)]);
        }
    }
    CHECK(inOrder && q.Next() == -1 && q.WaitingCount() == 0);
    q.Update(keys);
    CHECK(q.Next() == -1); // nothing changed
    // 7 changes, then 3: drawn in that order; the one on the screen goes first
    keys[7] = 2;
    q.Update(keys);
    keys[3] = 2;
    q.Update(keys);
    CHECK(q.WaitingCount() == 2 && q.Next() == 7 && q.Next(3) == 3 && q.Next(5) == 7);
    // 7 changes again while it waits: still once in the queue, still first
    keys[7] = 3;
    q.Update(keys);
    CHECK(q.WaitingCount() == 2 && q.Next() == 7);
    // 3 comes back to the state it was drawn with: its wait ends with nothing drawn
    keys[3] = 1;
    q.Update(keys);
    CHECK(q.WaitingCount() == 1 && !q.Waiting(3) && q.Waiting(7));
    q.Drawn(7, keys[7]);
    CHECK(q.Next() == -1);
    // 7 was drawn with its key of then: the same keys again leave it be, a later change of it waits again
    q.Update(keys);
    CHECK(q.Next() == -1);
    keys[7] = 1;
    q.Update(keys);
    CHECK(q.Next() == 7);
    // Drawn of a photo that does not wait, or of no photo: nothing changes
    q.Drawn(2, keys[2]);
    q.Drawn(-1, 1);
    q.Drawn(99, 1);
    CHECK(q.WaitingCount() == 1 && q.Next() == 7);
    // a state that changes between the drawing and Drawn: the photo shows the old one, so it goes on waiting
    q.Drawn(7, keys[7]);
    keys[1] = 5;
    q.Update(keys);
    CHECK(q.Next() == 1);
    const std::uint64_t taken = keys[1];
    keys[1] = 6;
    q.Update(keys);
    q.Drawn(1, taken);
    CHECK(q.Waiting(1) && q.Next() == 1);
    q.Drawn(1, keys[1]);
    CHECK(!q.Waiting(1) && q.Next() == -1);
    // a list of another length: every photo waits again
    q.Update(std::vector<std::uint64_t>(4, 1));
    CHECK(q.WaitingCount() == 4 && q.Next() == 0);
    // no photos at all
    PhotoQueue none;
    CHECK(none.Next() == -1 && none.Next(0) == -1);
}

void TestNumbers()
{
    dl::Config config;
    config.ParseString("[photo]\nlift = 0.5\nsaturation = -1\nwarmth = 0.1\n");
    const dl::PhotoLookSettings read = dl::ReadPhotoLook(config);
    CHECK(Near(read.lift, 0.2f) && Near(read.saturation, 0.0f) && Near(read.warmth, 0.1f));
    CHECK(Near(read.vignette, dl::PhotoLookSettings{}.vignette)); // not written: the default
    // the defaults are those of config/default.ini
    dl::Config shipped;
    if (shipped.LoadFile("config/default.ini").errors.empty())
    {
        const dl::PhotoLookSettings d = dl::ReadPhotoLook(shipped);
        const dl::PhotoLookSettings code;
        CHECK(Near(d.lift, code.lift) && Near(d.saturation, code.saturation) && Near(d.warmth, code.warmth) &&
              Near(d.vignette, code.vignette));
        CHECK(shipped.GetFloat("photo", "lift", -1.0f) >= 0.0f); // the section is there
    }
    else
    {
        CHECK(false); // config/default.ini not found from the working directory
    }
    // the registers from a grade: its first picture (rows 0 .. 1); the screen's vignette left out
    dl::GradeConstants g{};
    for (int row = 0; row < 4; ++row)
    {
        for (int i = 0; i < 4; ++i)
        {
            g.moment[row][i] = static_cast<float>(10 * row + i + 1);
        }
    }
    const dl::PhotoLookSettings look{0.01f, 0.9f, 0.05f, 0.4f};
    g.screen[0] = 0.002f;
    const dl::PhotoConstants a = dl::PhotoConstantsOf(g, look);
    CHECK(Near(a.grade[0][0], 1.0f) && Near(a.grade[0][3], 4.0f) && Near(a.grade[1][1], 12.0f));
    CHECK(Near(a.grade[1][0], 0.0f) && Near(a.grade[1][2], 0.002f) && Near(a.grade[1][3], g.moment[1][3])); // no vignette; the screen's dither and black level
    CHECK(Near(a.look[0], 0.01f) && Near(a.look[1], 0.9f) && Near(a.look[2], 0.05f) && Near(a.look[3], 0.4f));
    // a photo of its own moment: a photo of noon graded as noon, of the evening as the evening, each as the screen
    // grades that moment, whatever the screen shows
    const dl::LightingSettings lighting;
    dl::LightingSet noon;
    noon.contrast = 1.2f;
    noon.saturation = 1.1f;
    dl::LightingSet evening;
    evening.contrast = 0.9f;
    evening.saturation = 0.8f;
    const dl::PhotoConstants n = dl::MakePhotoConstants(lighting, noon, look);
    const dl::PhotoConstants e = dl::MakePhotoConstants(lighting, evening, look);
    const dl::GradeConstants screenNoon = dl::MakeGrade(lighting, noon, evening, false);
    const dl::GradeConstants screenEvening = dl::MakeGrade(lighting, evening, noon, false);
    bool asScreen = true;
    for (int i = 0; i < 4; ++i)
    {
        asScreen = asScreen && Near(n.grade[0][i], screenNoon.moment[0][i]) &&
                   Near(e.grade[0][i], screenEvening.moment[0][i]);
    }
    CHECK(asScreen && !Near(n.grade[0][2], e.grade[0][2]) && !Near(n.grade[0][3], e.grade[0][3]));
    // cbuffer Photo: three float4, as PhotoConstants
    std::ifstream file("shaders/photo.hlsl");
    std::stringstream text;
    text << file.rdbuf();
    // the fields in the order of PhotoConstants, grade (two registers) then look, and no other field of any type
    const std::vector<std::string> fields = PhotoFields(text.str());
    CHECK(fields == std::vector<std::string>({"float4 grade[2]", "float4 look"}));
    CHECK(sizeof(dl::PhotoConstants) == 3 * 16);
    // a field of another type between them, or after look, is seen
    CHECK(PhotoFields("cbuffer Photo\n{\n float4 grade[2]; // two\n float pad;\n float4 look;\n};\n").size() == 3);
    CHECK(PhotoFields("cbuffer Photo\n{\n    float4 grade[2];\n    float4 look;\n    uint more;\n};\n").size() == 3);
    // the photo and the screen grade through the one function of grade.hlsli, and both dither: neither keeps a copy
    // of the steps (StyleGrade called by itself), which a later change of the curve would miss
    for (const char* path : {"shaders/photo.hlsl", "shaders/post.hlsl"})
    {
        std::ifstream shader(path);
        std::stringstream all;
        all << shader.rdbuf();
        const std::string code = all.str();
        const bool shared = code.find("#include \"grade.hlsli\"") != std::string::npos &&
                            code.find("GradeMoment(") != std::string::npos &&
                            code.find("OrderedDither(") != std::string::npos &&
                            code.find("StyleGrade(") == std::string::npos;
        if (!shared)
        {
            std::printf("  %s does not grade and dither through shaders/grade.hlsli alone\n", path);
        }
        CHECK(shared);
    }
}

PhotoLook Look(float lift, float saturation, float warmth, float vignette)
{
    PhotoLook l;
    l.lift = lift;
    l.saturation = saturation;
    l.warmth = warmth;
    l.vignette = vignette;
    return l;
}

bool Same(const float3& a, const float3& b, float tolerance = 1.0e-5f)
{
    return Near(a.x, b.x, tolerance) && Near(a.y, b.y, tolerance) && Near(a.z, b.z, tolerance);
}

void TestLook()
{
    const PhotoLook off = Look(0.0f, 1.0f, 0.0f, 0.0f);
    CHECK(Same(InstantPhoto(float3(0.3f, 0.6f, 0.1f), 0.1f, 0.9f, off), float3(0.3f, 0.6f, 0.1f)));
    const PhotoLook look = Look(0.02f, 0.85f, 0.06f, 0.3f);
    // black prints the lift, in the centre and in a corner
    CHECK(Same(InstantPhoto(float3(0.0f, 0.0f, 0.0f), 0.5f, 0.5f, look), float3(0.02f, 0.02f, 0.02f)));
    CHECK(Same(InstantPhoto(float3(0.0f, 0.0f, 0.0f), 0.0f, 0.0f, look), float3(0.02f, 0.02f, 0.02f)));
    // saturation 0: grey of the colour's brightness
    const float3 grey = InstantPhoto(float3(0.8f, 0.2f, 0.1f), 0.5f, 0.5f, Look(0.0f, 0.0f, 0.0f, 0.0f));
    const float brightness = 0.2126f * 0.8f + 0.7152f * 0.2f + 0.0722f * 0.1f;
    CHECK(Near(grey.x, grey.y) && Near(grey.y, grey.z) && Near(grey.x, brightness));
    // the split tone: light warm, dark cool, mid grey as it is
    const PhotoLook tone = Look(0.0f, 1.0f, 0.1f, 0.0f);
    const float3 lightGrey = InstantPhoto(float3(0.8f, 0.8f, 0.8f), 0.5f, 0.5f, tone);
    const float3 darkGrey = InstantPhoto(float3(0.15f, 0.15f, 0.15f), 0.5f, 0.5f, tone);
    const float3 midGrey = InstantPhoto(float3(0.5f, 0.5f, 0.5f), 0.5f, 0.5f, tone);
    CHECK(lightGrey.x > lightGrey.y && lightGrey.y > lightGrey.z);
    CHECK(darkGrey.z > darkGrey.y && darkGrey.y > darkGrey.x);
    CHECK(Same(midGrey, float3(0.5f, 0.5f, 0.5f)));
    // the vignette: a corner keeps 1 - vignette of the centre's light, half-way along an edge 1 - vignette / 2
    const PhotoLook vignette = Look(0.0f, 1.0f, 0.0f, 0.4f);
    const float3 white(1.0f, 1.0f, 1.0f);
    CHECK(Same(InstantPhoto(white, 0.5f, 0.5f, vignette), white));
    CHECK(Near(InstantPhoto(white, 1.0f, 1.0f, vignette).x, 0.6f));
    CHECK(Near(InstantPhoto(white, 0.0f, 0.5f, vignette).x, 0.8f));
    // nothing leaves 0 .. 1, whatever comes in
    bool inside = true;
    const PhotoLook most = Look(0.2f, 1.0f, 0.3f, 1.0f);
    for (float c = -0.5f; c <= 2.0f; c += 0.25f)
    {
        for (float u = 0.0f; u <= 1.0f; u += 0.25f)
        {
            const float3 p = InstantPhoto(float3(c, 1.0f - c, c * 0.5f), u, 1.0f - u, most);
            inside = inside && p.x >= 0.0f && p.x <= 1.0f && p.y >= 0.0f && p.y <= 1.0f && p.z >= 0.0f && p.z <= 1.0f;
        }
    }
    CHECK(inside);
}

} // namespace

int main()
{
    TestKey();
    TestQueue();
    TestNumbers();
    TestLook();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
