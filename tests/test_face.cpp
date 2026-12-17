// test_face.cpp - tests of a character's face on the CPU (render/CharacterFace.h; no window, no GPU).
//   g++ -std=c++20 -O2 -Wall -Wextra -I src tests/test_face.cpp -o test_face
//   MSVC (Developer PowerShell):  .\tests\run_tests.ps1 -Only face
// What is checked:
//   1. the curve of a blink: open before, shut in the middle, open after, only rising while closing
//   2. the blink by itself: none (and no change to send) in the first wait, one within the longest wait, the
//      same blinks for the same seed; a model without "blink" never blinks; faces seeded 1 and 2 (the game's two
//      figures) first blink apart, and one seeded 0 blinks too
//   3. the face by name: an unknown name refused and the face kept, "" and "neutral" clear it, a new face fades in
//      as the old fades out, the weight held to 0 .. 1; a face bound to no model refuses any face's name, shows none
//   4. VRM 1.0's rules: a binary expression is 0 or 1; an expression that blocks the blink keeps the eyes open, one
//      that blends weakens the blink by its own weight, a block of the mouth holds "aa" at 0 and leaves the blink
//      whole, a blend of the look-at weakens "lookUp"; the effects on one group add up, a block counting as 1 at any
//      weight; a binary expression under any effect is hidden whole; a wink (blinkLeft) holds the blink back by its
//      weight, and fading in or out while a blink is shut moves the lids a little each frame; the presets' groups
//      by name
//   5. the sum of moves: each vertex moved by the weights times the moves, unmoved vertices at 0, four floats a vertex
// Returns 1 when a check fails.

#include "check.h"
#include "render/CharacterFace.h"

#include <cmath>
#include <cstdio>

namespace
{

bool Near(float a, float b, float tolerance = 1.0e-5f)
{
    return std::fabs(a - b) <= tolerance;
}

dl::SkinExpression Expression(const char* name, std::uint32_t vertex, float dy)
{
    dl::SkinExpression e;
    e.name = name;
    dl::SkinMove move;
    move.vertex = vertex;
    move.delta[1] = dy;
    e.moves.push_back(move);
    return e;
}

/// A face of four vertices: blink moves vertex 0 down, happy vertex 1 up, aa vertex 2 down, sad vertex 0 and 1.
dl::SkinModel Model()
{
    dl::SkinModel model;
    model.vertices.resize(4);
    model.expressions.push_back(Expression("blink", 0, -0.01f));
    model.expressions.push_back(Expression("happy", 1, 0.002f));
    model.expressions.push_back(Expression("aa", 2, -0.02f));
    dl::SkinExpression sad = Expression("sad", 0, 0.001f);
    sad.moves.push_back({1, {0.0f, 0.003f, 0.0f}});
    model.expressions.push_back(sad);
    return model;
}

constexpr int kBlink = 0;
constexpr int kHappy = 1;
constexpr int kMouth = 2; // "aa"
constexpr int kSad = 3;

void TestCurve()
{
    const dl::BlinkTiming t;
    CHECK(BlinkWeight(-0.1f, t) == 0.0f && BlinkWeight(0.0f, t) == 0.0f);
    CHECK(Near(BlinkWeight(t.closeSeconds * 0.5f, t), 0.5f));
    CHECK(BlinkWeight(t.closeSeconds + 0.5f * t.holdSeconds, t) == 1.0f);
    CHECK(BlinkWeight(t.closeSeconds + t.holdSeconds + t.openSeconds + 0.01f, t) == 0.0f);
    bool rising = true;
    for (int i = 1; i <= 60; ++i)
    {
        rising =
            rising && BlinkWeight(t.closeSeconds * i / 60.0f, t) >= BlinkWeight(t.closeSeconds * (i - 1) / 60.0f, t);
    }
    CHECK(rising);
}

void TestBlink()
{
    const dl::SkinModel model = Model();
    dl::CharacterFace face(model, 7u);
    const float dt = 1.0f / 60.0f;
    // never shut within the shortest wait, and nothing to send to the GPU meanwhile
    float most = 0.0f;
    float clock = 0.0f;
    bool changed = false;
    for (; clock < face.blink.leastGap - 0.05f; clock += dt)
    {
        changed = face.Advance(dt) || changed;
        most = std::max(most, face.Weights()[kBlink]);
    }
    CHECK(most == 0.0f && !changed);
    // shut once within the longest wait and the blink after it, open again at the end
    float firstShut = -1.0f;
    for (; clock < face.blink.mostGap + 1.0f; clock += dt)
    {
        changed = face.Advance(dt) || changed;
        if (firstShut < 0.0f && face.Weights()[kBlink] > 0.99f)
        {
            firstShut = clock;
        }
    }
    CHECK(firstShut > 0.0f && changed); // a blink changes the weights
    // the same seed: the same blinks
    dl::CharacterFace again(model, 7u);
    float againShut = -1.0f;
    for (float c = 0.0f; c < face.blink.mostGap + 1.0f && againShut < 0.0f; c += dt)
    {
        again.Advance(dt);
        againShut = again.Weights()[kBlink] > 0.99f ? c : -1.0f;
    }
    CHECK(Near(againShut, firstShut, 1.0e-3f));
    // no blink in the model: nothing moves
    dl::SkinModel noBlink = model;
    noBlink.expressions[kBlink].name = "wink";
    dl::CharacterFace still(noBlink, 7u);
    float closed = 0.0f;
    for (int i = 0; i < 600; ++i)
    {
        still.Advance(dt);
        closed = std::max(closed, still.Weights()[kBlink]);
    }
    CHECK(closed == 0.0f); // never, over ten seconds
}

/// The time of the first blink of a face made with `seed`: the first frame its blink shows.
float FirstBlink(std::uint32_t seed)
{
    const dl::SkinModel model = Model();
    dl::CharacterFace face(model, seed);
    for (int i = 1; i < 60 * 10; ++i)
    {
        face.Advance(1.0f / 60.0f);
        if (face.Weights()[kBlink] > 0.0f)
        {
            return static_cast<float>(i) / 60.0f;
        }
    }
    return -1.0f;
}

void TestSeeds()
{
    // the two figures of the game (seeds 1 and 2) do not blink together the first time: their first blinks are
    // further apart than a blink is long
    const dl::BlinkTiming timing;
    const float length = timing.closeSeconds + timing.holdSeconds + timing.openSeconds;
    const float one = FirstBlink(1u);
    const float two = FirstBlink(2u);
    CHECK(one > 0.0f && two > 0.0f && std::fabs(one - two) > length);
    CHECK(FirstBlink(0u) > 0.0f); // seed 0 still blinks (xorshift from 0 stays 0)
}

void TestByName()
{
    const dl::SkinModel model = Model();
    dl::CharacterFace face(model); // the blink moves its own weight only: the faces here are not touched by it
    CHECK(face.SetFace("happy"));
    CHECK(face.Face() == kHappy);
    CHECK(!face.SetFace("joyful") && face.Face() == kHappy); // not in the model: refused, the face kept
    face.Advance(face.fadeSeconds * 0.5f);
    CHECK(Near(face.Weights()[kHappy], 0.5f));
    face.Advance(face.fadeSeconds);
    CHECK(Near(face.Weights()[kHappy], 1.0f));
    // a new face: the old one fades out as it fades in
    CHECK(face.SetFace("sad", 0.6f));
    face.Advance(face.fadeSeconds * 0.5f);
    CHECK(Near(face.Weights()[kHappy], 0.5f) && Near(face.Weights()[kSad], 0.5f));
    face.Advance(face.fadeSeconds);
    CHECK(Near(face.Weights()[kHappy], 0.0f) && Near(face.Weights()[kSad], 0.6f));
    // no face
    CHECK(face.SetFace("neutral") && face.Face() == -1);
    face.Advance(1.0f);
    CHECK(face.Weights()[kSad] == 0.0f && face.Weights()[kHappy] == 0.0f);
    // a weight past 1 is held to 1; "" clears the face
    CHECK(face.SetFace("happy", 3.0f));
    face.Advance(1.0f);
    CHECK(face.Weights()[kHappy] == 1.0f);
    CHECK(face.SetFace("") && face.Face() == -1);
    face.Advance(1.0f);
    CHECK(face.Weights()[kHappy] == 0.0f);
    // a face bound to no model (no traveller was read): every name refused, no face kept, nothing to show
    dl::CharacterFace none;
    CHECK(!none.SetFace("happy") && none.Face() == -1);
    CHECK(none.SetFace("neutral") && none.SetFace(""));
    CHECK(!none.Advance(1.0f) && none.Weights().empty());
}

void TestRules()
{
    dl::SkinModel model = Model();
    model.expressions[kHappy].binary = true;
    model.expressions[kHappy].overrideBlink = dl::ExpressionOverride::Block;
    model.expressions[kSad].overrideBlink = dl::ExpressionOverride::Blend;
    model.expressions[kSad].overrideMouth = dl::ExpressionOverride::Block;
    dl::CharacterFace face(model);
    // the eyes shut by name, with no other face: all of the blink
    CHECK(face.SetFace("blink"));
    face.Advance(1.0f);
    CHECK(face.Weights()[kBlink] == 1.0f);
    // binary: 0.4 shows 0, 0.6 shows 1
    CHECK(face.SetFace("happy", 0.4f));
    face.Advance(1.0f);
    CHECK(face.Weights()[kHappy] == 0.0f);
    CHECK(face.SetFace("happy", 0.6f));
    face.Advance(1.0f);
    CHECK(face.Weights()[kHappy] == 1.0f);
    // block: the blink held at 0 while happy shows, whatever it is doing
    float most = 0.0f;
    for (int i = 0; i < 60 * 8; ++i)
    {
        face.Advance(1.0f / 60.0f);
        most = std::max(most, face.Weights()[kBlink]);
    }
    CHECK(most == 0.0f);
    // blend: sad at 0.75 leaves a quarter of a blink (its block of the mouth is checked with "aa" below)
    dl::SkinModel blended = Model();
    blended.expressions[kSad].overrideBlink = dl::ExpressionOverride::Blend;
    blended.expressions[kSad].overrideMouth = dl::ExpressionOverride::Block;
    dl::CharacterFace sad(blended);
    sad.fadeSeconds = 0.0f; // whole at once
    float strongest = 0.0f;
    CHECK(sad.SetFace("sad", 0.75f));
    for (int i = 0; i < 60 * 8; ++i)
    {
        sad.Advance(1.0f / 60.0f);
        strongest = std::max(strongest, sad.Weights()[kBlink]);
    }
    CHECK(Near(strongest, 0.25f, 1.0e-4f));
    CHECK(Near(sad.Weights()[kSad], 0.75f));
    // a block of the mouth only: the blink whole
    dl::SkinModel mouthOnly = Model();
    mouthOnly.expressions[kSad].overrideMouth = dl::ExpressionOverride::Block;
    dl::CharacterFace quiet(mouthOnly);
    strongest = 0.0f;
    CHECK(quiet.SetFace("sad"));
    for (int i = 0; i < 60 * 8; ++i)
    {
        quiet.Advance(1.0f / 60.0f);
        strongest = std::max(strongest, quiet.Weights()[kBlink]);
    }
    CHECK(strongest == 1.0f);
    // the mouth's group: "aa" shown, then sad comes in over it; while both show, sad's block holds the mouth at 0
    dl::CharacterFace speaking(mouthOnly);
    CHECK(speaking.SetFace("aa"));
    speaking.Advance(1.0f);
    CHECK(speaking.Weights()[kMouth] == 1.0f);
    CHECK(speaking.SetFace("sad"));
    speaking.Advance(speaking.fadeSeconds * 0.25f); // aa at 0.75 of its own, sad at 0.25
    CHECK(speaking.Weights()[kMouth] == 0.0f && Near(speaking.Weights()[kSad], 0.25f));
    // the look-at's group: lookUp shown, then sad at 0.8 comes in blending it; the look keeps (1 - sad) of itself
    dl::SkinModel looking = Model();
    looking.expressions.push_back(Expression("lookUp", 3, 0.001f));
    looking.expressions[kSad].overrideLookAt = dl::ExpressionOverride::Blend;
    const int kLook = 4;
    dl::CharacterFace eyes(looking);
    CHECK(eyes.SetFace("lookUp"));
    eyes.Advance(1.0f);
    CHECK(eyes.SetFace("sad", 0.8f));
    eyes.Advance(eyes.fadeSeconds * 0.5f); // lookUp at 0.5 of its own, sad at 0.5
    CHECK(Near(eyes.Weights()[kLook], 0.5f * (1.0f - 0.5f)) && Near(eyes.Weights()[kSad], 0.5f));
    // several overrides of one group add up (VRM 1.0): a blink held shut, sad (blend, 0.6) fading out as angry
    // (blend, 0.8) fades in; half way sad is at 0.1 and angry at 0.5, so the blink keeps 1 - 0.6 of itself. The
    // strongest alone would leave 0.5.
    dl::SkinModel two = Model();
    dl::SkinExpression angry = Expression("angry", 3, 0.001f);
    angry.overrideBlink = dl::ExpressionOverride::Blend;
    two.expressions.push_back(angry);
    two.expressions[kSad].overrideBlink = dl::ExpressionOverride::Blend;
    dl::CharacterFace both(two);
    both.blink.holdSeconds = 1000.0f; // the first blink, once it comes, stays shut
    both.fadeSeconds = 1.0f;
    CHECK(both.SetFace("sad", 0.6f));
    both.Advance(10.0f); // sad whole; the first blink begins
    CHECK(both.SetFace("angry", 0.8f));
    both.Advance(0.5f);
    CHECK(Near(both.Weights()[kSad], 0.1f) && Near(both.Weights()[4], 0.5f));
    CHECK(Near(both.Weights()[kBlink], 0.4f));
    // a block among them takes all of it: sad, now a block, counts as 1 at 0.1 of its own weight (counted as its
    // weight, sad and angry would leave the blink 0.4). Taking the strongest alone gives 0 here too: this case checks
    // the block's count, the blend case above the adding up
    two.expressions[kSad].overrideBlink = dl::ExpressionOverride::Block;
    dl::CharacterFace blocked(two);
    blocked.blink.holdSeconds = 1000.0f;
    blocked.fadeSeconds = 1.0f;
    CHECK(blocked.SetFace("sad", 0.6f));
    blocked.Advance(10.0f);
    CHECK(blocked.SetFace("angry", 0.8f));
    blocked.Advance(0.5f); // sad (now a block) at 0.1, angry at 0.5
    CHECK(blocked.Weights()[kBlink] == 0.0f);
    // a binary expression under any effect is hidden whole: "aa" (binary) shown, sad (blending the mouth) comes in;
    // aa at 0.75 shows as 1, and sad at 0.25 hides it, with no 0.75 of a mouth
    dl::SkinModel binary = Model();
    binary.expressions[kMouth].binary = true;
    binary.expressions[kSad].overrideMouth = dl::ExpressionOverride::Blend;
    dl::CharacterFace mouth(binary);
    CHECK(mouth.SetFace("aa"));
    mouth.Advance(1.0f);
    CHECK(mouth.Weights()[kMouth] == 1.0f);
    CHECK(mouth.SetFace("sad"));
    mouth.Advance(mouth.fadeSeconds * 0.25f);
    CHECK(mouth.Weights()[kMouth] == 0.0f && Near(mouth.Weights()[kSad], 0.25f));
    // a wink (blinkLeft, of the blink's own group) moves the lid itself: the blink waits while it shows, then
    // runs again
    dl::SkinModel winking = Model();
    winking.expressions.push_back(Expression("blinkLeft", 0, -0.01f));
    const int kWink = 4;
    dl::CharacterFace wink(winking);
    wink.fadeSeconds = 0.0f;
    CHECK(wink.SetFace("blinkLeft"));
    float blinked = 0.0f;
    for (int i = 0; i < 60 * 8; ++i)
    {
        wink.Advance(1.0f / 60.0f);
        blinked = std::max(blinked, wink.Weights()[kBlink]);
    }
    CHECK(blinked == 0.0f && wink.Weights()[kWink] == 1.0f);
    CHECK(wink.SetFace(""));
    for (int i = 0; i < 60 * 8; ++i)
    {
        wink.Advance(1.0f / 60.0f);
        blinked = std::max(blinked, wink.Weights()[kBlink]);
    }
    CHECK(blinked == 1.0f);
    // a wink set with a fade while a blink is shut: the blink gives way as the wink comes in, a little each frame;
    // then the wink fading out while the blink is still shut lets it back in as gradually
    dl::CharacterFace fading(winking);
    fading.blink.holdSeconds = 1000.0f; // the first blink, once it comes, stays shut
    const float frame = 1.0f / 240.0f;
    for (int i = 0; i < 240 * 10 && fading.Weights()[kBlink] < 1.0f; ++i)
    {
        fading.Advance(frame);
    }
    CHECK(fading.Weights()[kBlink] == 1.0f);
    CHECK(fading.SetFace("blinkLeft"));
    float jump = 0.0f;
    float last = 1.0f;
    for (int i = 0; i < 120; ++i) // half a second, past the fade's 0.15
    {
        fading.Advance(frame);
        jump = std::max(jump, std::fabs(fading.Weights()[kBlink] - last));
        last = fading.Weights()[kBlink];
    }
    CHECK(jump < 0.05f && last == 0.0f && fading.Weights()[kWink] == 1.0f);
    CHECK(fading.SetFace(""));
    for (int i = 0; i < 120; ++i)
    {
        fading.Advance(frame);
        jump = std::max(jump, std::fabs(fading.Weights()[kBlink] - last));
        last = fading.Weights()[kBlink];
    }
    CHECK(jump < 0.05f && last == 1.0f);
    // the groups by name
    CHECK(dl::GroupOf("blinkLeft") == dl::OverrideGroup::Blink && dl::GroupOf("lookDown") == dl::OverrideGroup::LookAt);
    CHECK(dl::GroupOf("oh") == dl::OverrideGroup::Mouth && dl::GroupOf("happy") == dl::OverrideGroup::None);
}

void TestSum()
{
    const dl::SkinModel model = Model();
    std::vector<float> out;
    dl::SumMoves(model, {0.5f, 1.0f, 0.0f, 1.0f}, out);
    CHECK(out.size() == 16);
    CHECK(Near(out[0 * 4 + 1], 0.5f * -0.01f + 0.001f));     // blink at half and sad
    CHECK(Near(out[1 * 4 + 1], 0.002f + 0.003f));            // happy and sad
    CHECK(out[2 * 4 + 1] == 0.0f && out[3 * 4 + 1] == 0.0f); // the mouth at 0, vertex 3 never moved
    CHECK(out[0] == 0.0f && out[3] == 0.0f && out[7] == 0.0f);
    dl::SumMoves(model, {}, out); // no weights: all at rest
    bool rest = out.size() == 16;
    for (float v : out)
    {
        rest = rest && v == 0.0f;
    }
    CHECK(rest);
}

} // namespace

int main()
{
    TestCurve();
    TestBlink();
    TestSeeds();
    TestByName();
    TestRules();
    TestSum();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
