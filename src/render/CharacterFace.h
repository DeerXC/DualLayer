// CharacterFace.h - a character's face on the CPU (docs/DESIGN.md 6.7): the weights of its VRM 1.0 expressions (the
// face set by name, the blink that runs by itself, the overrides between them) and the sum of their moves that the GPU
// adds to the vertices before skinning (VSSkinned, t13).
// Why the sum on the CPU: one or two expressions show at a time, and summing their moves costs less than the upload
// that follows: every vertex goes up on a frame whose weights changed (about 24k for player.vrm, 380 KB), none on a
// still one, and the vertex shader reads one float4 per vertex. A list of moves per vertex with the
// weights in a cbuffer would upload nothing each frame but needs an offset and a count per vertex and a loop in the
// shader; it pays when many expressions mix, and a line spoken sets one, with no shapes of the mouth yet.
// Header-only and with no Windows, so tests/test_face.cpp checks it as it is.
#pragma once

#include "render/SkinModel.h"

#include <algorithm>
#include <cstdint>
#include <string>
#include <vector>

namespace dl
{

/// The shape and the rhythm of a blink. People blink every 2 to 6 seconds; a blink takes about a fifth of a second,
/// closing faster than it opens.
struct BlinkTiming
{
    float closeSeconds = 0.06f; ///< UNITS: seconds from open to shut
    float holdSeconds = 0.04f;  ///< UNITS: seconds shut
    float openSeconds = 0.12f;  ///< UNITS: seconds from shut to open
    float leastGap = 2.0f;      ///< UNITS: seconds: the shortest wait between two blinks
    float mostGap = 6.0f;       ///< UNITS: seconds: the longest
};

/// The weight of the eyes' "blink" `t` seconds after a blink began: 0 to 1 while closing, 1 while shut, 1 to 0 while
/// opening (each a smoothstep, so the lids start and stop softly), 0 before and after.
inline float BlinkWeight(float t, const BlinkTiming& timing)
{
    const auto smooth = [](float x)
    {
        x = std::clamp(x, 0.0f, 1.0f);
        return x * x * (3.0f - 2.0f * x);
    };
    if (t <= 0.0f)
    {
        return 0.0f;
    }
    if (t < timing.closeSeconds)
    {
        return smooth(t / timing.closeSeconds);
    }
    t -= timing.closeSeconds;
    if (t < timing.holdSeconds)
    {
        return 1.0f;
    }
    t -= timing.holdSeconds;
    if (t < timing.openSeconds)
    {
        return 1.0f - smooth(t / timing.openSeconds);
    }
    return 0.0f;
}

/// The groups an expression's override acts on (VRM 1.0 overrideBlink, overrideLookAt, overrideMouth).
enum class OverrideGroup
{
    None, ///< an expression in none of them
    Blink,
    LookAt,
    Mouth,
};

/// The group of the VRM preset named `name`: blink, blinkLeft, blinkRight; lookUp .. lookRight; aa, ih, ou, ee, oh.
inline OverrideGroup GroupOf(const std::string& name)
{
    static const char* const blinks[] = {"blink", "blinkLeft", "blinkRight"};
    static const char* const looks[] = {"lookUp", "lookDown", "lookLeft", "lookRight"};
    static const char* const mouths[] = {"aa", "ih", "ou", "ee", "oh"};
    const auto among = [&name](const auto& names)
    { return std::find(std::begin(names), std::end(names), name) != std::end(names); };
    return among(blinks)   ? OverrideGroup::Blink
           : among(looks)  ? OverrideGroup::LookAt
           : among(mouths) ? OverrideGroup::Mouth
                           : OverrideGroup::None;
}

/// The expressions of one character and their weights this frame. Use: one per drawn character; SetFace when a line
/// of dialogue names a face, Advance every frame, then Weights (or SumMoves) for the GPU.
/// BORROWS the model's expressions: the model outlives the face, and a face is made again when its model is read
/// again (Gpu::Init does both).
class CharacterFace
{
  public:
    CharacterFace() = default;

    /// The expressions of `model`, all at 0; `seed` picks the first wait before a blink (two characters made with
    /// different seeds do not blink together).
    explicit CharacterFace(const SkinModel& model, std::uint32_t seed = 1u) : m_random(Scatter(seed))
    {
        m_expressions = &model.expressions;
        m_weights.assign(model.expressions.size(), 0.0f);
        m_shown.assign(model.expressions.size(), 0.0f);
        m_next.assign(model.expressions.size(), 0.0f);
        for (const SkinExpression& e : model.expressions)
        {
            m_groups.push_back(GroupOf(e.name));
        }
        m_blink = Find("blink");
        m_wait = NextGap();
    }

    /// The face named `name` (an expression of the model: a VRM preset such as "happy", or VRoid's own) at `weight`,
    /// in place of the one before, which fades out as this one fades in. "" or "neutral" with no expression of that
    /// name: no face. False (and the face as it was): the model has no expression of that name.
    bool SetFace(const std::string& name, float weight = 1.0f)
    {
        int found = -1;
        if (!name.empty())
        {
            found = Find(name);
            if (found < 0 && name != "neutral")
            {
                return false;
            }
        }
        m_face = found;
        m_faceWeight = std::clamp(weight, 0.0f, 1.0f);
        return true;
    }

    /// The face as set (-1: none).
    int Face() const
    {
        return m_face;
    }

    /// Moves the fades and the blink on by `dt` seconds. True when Weights changed (the GPU's sums are then out of
    /// date); false while the face is still, which is most of the time.
    bool Advance(float dt)
    {
        if (m_expressions == nullptr || !(dt > 0.0f) || m_expressions->size() != m_weights.size())
        {
            return false; // no model, no time, or a model read again with another number of expressions under a
                          // face made for the one before (the same number is not caught: make the face again)
        }
        // the face: each expression's weight walks toward its target at one whole weight per fadeSeconds, so a
        // change of 0.4 takes 0.4 of it
        const float step = fadeSeconds > 0.0f ? dt / fadeSeconds : 1.0f;
        for (std::size_t i = 0; i < m_weights.size(); ++i)
        {
            const float target = static_cast<int>(i) == m_face ? m_faceWeight : 0.0f;
            const float now = m_weights[i];
            m_weights[i] = target > now ? std::min(target, now + step) : std::max(target, now - step);
        }
        // the blink: wait, then the curve of BlinkWeight, then a new wait
        if (m_blinking >= 0.0f)
        {
            m_blinking += dt;
            const float length = blink.closeSeconds + blink.holdSeconds + blink.openSeconds;
            if (m_blinking >= length)
            {
                m_blinking = -1.0f;
                m_wait = NextGap();
            }
        }
        else
        {
            m_wait -= dt;
            if (m_wait <= 0.0f)
            {
                m_blinking = 0.0f;
            }
        }
        return Resolve();
    }

    /// The weight each expression shows this frame (as many as the model has), with VRM 1.0's rules applied: a
    /// binary expression is 0 or 1, and one that overrides the blink, the look-at or the mouth holds them at 0
    /// (block) or weakens them by its own weight (blend), the effects of several adding up; a binary expression under
    /// any effect is hidden whole.
    const std::vector<float>& Weights() const
    {
        return m_shown;
    }

    BlinkTiming blink;         ///< the blink's shape and rhythm
    float fadeSeconds = 0.15f; ///< UNITS: seconds for a weight to move by 1 (a face from 0 to whole)

  private:
    int Find(const std::string& name) const
    {
        if (m_expressions == nullptr)
        {
            return -1; // a face made by the default constructor, bound to no model
        }
        for (std::size_t i = 0; i < m_expressions->size(); ++i)
        {
            if ((*m_expressions)[i].name == name)
            {
                return static_cast<int>(i);
            }
        }
        return -1;
    }

    /// `seed` spread over all 32 bits (Knuth's multiplicative hash), never 0: xorshift from 1 and from 2 begins with
    /// nearly the same numbers, so faces seeded 1 and 2 would blink together the first time.
    static std::uint32_t Scatter(std::uint32_t seed)
    {
        const std::uint32_t spread = seed * 2654435761u;
        return spread == 0u ? 1u : spread;
    }

    /// A wait between leastGap and mostGap seconds, from a small generator of the face's own (xorshift32), so a test
    /// and a shot see the same blinks every run.
    float NextGap()
    {
        m_random ^= m_random << 13;
        m_random ^= m_random >> 17;
        m_random ^= m_random << 5;
        const float unit = static_cast<float>(m_random % 10000u) / 10000.0f;
        return blink.leastGap + (blink.mostGap - blink.leastGap) * unit;
    }

    /// What Weights gives from m_weights and the blink: binary rounding first, then the overrides of each expression
    /// that shows. Made in m_next and swapped in; true when it differs from the frame before.
    bool Resolve()
    {
        const std::vector<SkinExpression>& list = *m_expressions;
        // a face of the blink's own group (blinkLeft, a wink) moves the lids itself: the blink that runs by itself
        // gives way to it, or each blink would move that lid twice as far. It keeps 1 - the share the group's other
        // faces take (their weights added up, held to 1), so a wink that fades in or out while a blink runs moves the
        // lids as gradually as its fade
        float lidsTaken = 0.0f;
        for (std::size_t i = 0; i < list.size(); ++i)
        {
            if (static_cast<int>(i) != m_blink && m_groups[i] == OverrideGroup::Blink)
            {
                lidsTaken += m_weights[i];
            }
        }
        lidsTaken = std::min(lidsTaken, 1.0f);
        for (std::size_t i = 0; i < list.size(); ++i)
        {
            float w = m_weights[i];
            if (static_cast<int>(i) == m_blink && m_blinking >= 0.0f)
            {
                w = std::max(w, BlinkWeight(m_blinking, blink) * (1.0f - lidsTaken));
            }
            m_next[i] = list[i].binary ? (w > 0.5f ? 1.0f : 0.0f) : w;
        }
        // VRM 1.0: an expression's override acts on its group while its own weight (binary: as rounded) is over 0;
        // the effects on a group add up, a block as 1 and a blend as that weight, and the group keeps
        // 1 - saturate(sum) of itself. The groups' own members do not override one another.
        float effect[4] = {0.0f, 0.0f, 0.0f, 0.0f}; // by OverrideGroup
        for (std::size_t i = 0; i < list.size(); ++i)
        {
            const float w = m_next[i];
            if (w <= 0.0f)
            {
                continue;
            }
            const struct
            {
                OverrideGroup group;
                ExpressionOverride rule;
            } overrides[] = {{OverrideGroup::Blink, list[i].overrideBlink},
                             {OverrideGroup::LookAt, list[i].overrideLookAt},
                             {OverrideGroup::Mouth, list[i].overrideMouth}};
            for (const auto& o : overrides)
            {
                if (o.rule == ExpressionOverride::None || m_groups[i] == o.group)
                {
                    continue;
                }
                effect[static_cast<int>(o.group)] += o.rule == ExpressionOverride::Block ? 1.0f : w;
            }
        }
        bool changed = false;
        for (std::size_t i = 0; i < list.size(); ++i)
        {
            const float on = std::clamp(effect[static_cast<int>(m_groups[i])], 0.0f, 1.0f); // None: never added to
            // a binary expression shows whole or not at all: any effect on it hides it
            m_next[i] = list[i].binary ? (on > 0.0f ? 0.0f : m_next[i]) : m_next[i] * (1.0f - on);
            changed = changed || m_next[i] != m_shown[i];
        }
        m_shown.swap(m_next);
        return changed;
    }

    const std::vector<SkinExpression>* m_expressions = nullptr;
    std::vector<float> m_weights;        ///< each expression's own weight, fading toward its target
    std::vector<float> m_shown;          ///< what Weights gives
    std::vector<float> m_next;           ///< Resolve's working copy (kept, so a frame allocates nothing)
    std::vector<OverrideGroup> m_groups; ///< the group of each expression, found once by its name
    int m_face = -1;
    float m_faceWeight = 0.0f;
    int m_blink = -1;         ///< the expression "blink"; -1: the model has none, so it never blinks
    float m_wait = 0.0f;      ///< UNITS: seconds until the next blink
    float m_blinking = -1.0f; ///< UNITS: seconds into the blink now; below 0: not blinking
    std::uint32_t m_random = 1u;
};

/// The moves of `weights` (one per expression of `model`) summed per vertex: `out` gets four floats a vertex (x, y, z
/// in model space at rest, then 0), as the GPU reads them. Expressions at 0 cost nothing.
inline void SumMoves(const SkinModel& model, const std::vector<float>& weights, std::vector<float>& out)
{
    out.assign(model.vertices.size() * 4, 0.0f);
    const std::size_t count = std::min(weights.size(), model.expressions.size());
    for (std::size_t e = 0; e < count; ++e)
    {
        const float w = weights[e];
        if (w == 0.0f)
        {
            continue;
        }
        for (const SkinMove& move : model.expressions[e].moves)
        {
            if (move.vertex >= model.vertices.size())
            {
                continue; // the reader refuses such a move; a model built in code might not
            }
            float* at = &out[static_cast<std::size_t>(move.vertex) * 4];
            at[0] += w * move.delta[0];
            at[1] += w * move.delta[1];
            at[2] += w * move.delta[2];
        }
    }
}

} // namespace dl
