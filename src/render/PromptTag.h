// PromptTag.h - the key prompt (scene/Prompts.h) as a paper tag beside the thing it is for (docs/DESIGN.md 10.5, 10.6).
// Tag:     a small white sheet (render/PaperInk.h) with the name of the thing, the key as its cap and the verb, and a pencil line
//          from it to the thing. Of two things close together it is seen which one E takes, and the eye stays on the thing.
//          Rejected: a row at the bottom of the screen for all of them, because it says what the key does and not to what.
// Place:   Picture::Project (scene/Picture.h) gives the point of the thing in the picture. The tag stands at the side of it that
//          is away from the middle, clear of the column in which she is seen from behind (kHerHalf), and inside the margins.
//          The side changes only once the point is past the middle by kSideHold, so it does not jump as she turns.
// Strip:   a prompt with no thing in the picture (the camera, the notebook, the keys that walk) stands at the bottom in the
//          middle, on the paper of the notebook; AddStrip writes several keys on one strip.
// Showing: what is asked for comes in kInSeconds and goes in kOutSeconds; another prompt waits until the one before has gone. The cap
//          is filled while its key is down and for a moment after, so a press is answered where the player looks.
// Space:   screen pixels, (0, 0) the top left, +y down. UNITS: seconds, metres (Vec3).
// Plain C++, no Windows (tests/test_words.cpp).
#pragma once

#include "core/Gamepad.h"
#include "core/Text.h"
#include "render/Hud.h"
#include "render/OverlayBatch.h"
#include "render/PaperInk.h"
#include "scene/Camera.h"
#include "scene/Prompts.h"

#include <algorithm>
#include <cmath>
#include <initializer_list>
#include <string>

namespace dl::prompttag
{

inline constexpr float kHerHalf = 0.11f;    ///< of the height: half of the column in the middle where she stands. TUNE
inline constexpr float kBodyHalf = 0.06f;   ///< of the height: half of her body: a point nearer to the middle is behind her. TUNE
inline constexpr float kReach = 0.035f;     ///< of the height: from the point of the thing to the tag. TUNE
inline constexpr float kMargin = 0.04f;     ///< of the height: the tag never comes nearer to an edge of the window. TUNE
inline constexpr float kSideHold = 0.03f;   ///< of the width: so far past the middle the side changes. TUNE
inline constexpr float kInSeconds = 0.12f;  ///< UNITS: seconds. TUNE: 0.1 .. 0.2, longer feels late
inline constexpr float kOutSeconds = 0.08f; ///< UNITS: seconds. TUNE
inline constexpr float kDownSeconds = 0.15f; ///< UNITS: seconds the cap stays filled after its key is up. TUNE
inline constexpr float kLeap = 0.6f;        ///< UNITS: metres: a point that moves farther in one frame is another thing's

/// One key of a strip and what it does (rows of data/text_ja.tsv).
struct Key
{
    const char* key;
    const char* does;
    float down = 0.0f; ///< 0 .. 1: how far its cap is filled
};

/// The gap between a cap and its words, and three of them between two keys.
inline float KeyGap(float scale)
{
    return std::round(0.5f * OverlayBatch::TextHeight(scale));
}

inline float KeyWidth(const Key& k, float scale)
{
    return ink::KeycapWidth(pad::Say(k.key), scale) + KeyGap(scale) + std::round(OverlayBatch::TextWidth(text::Say(k.does), scale));
}

/// The cap of `k` and its words from (x, y) on: y the top of the words.
inline void AddKey(OverlayBatch& batch, float x, float y, float scale, const Key& k, float alpha)
{
    const float cap = ink::AddKeycap(batch, x, y, scale, pad::Say(k.key), alpha, k.down);
    batch.AddText(x + cap + KeyGap(scale), y, scale, text::Say(k.does), ink::Pencil(alpha));
}

/// The sheet of a tag or a strip in a window `height` high.
inline void AddCard(OverlayBatch& batch, float x, float y, float w, float h, float height, float alpha)
{
    ink::AddSheet(batch, x, y, w, h, std::max(2.0f, std::round(height / 360.0f)), ink::White(0.97f * alpha));
}

/// `keys` on one strip at the bottom in the middle; `label` ("": none) on the strip before them. Smaller letters where it would be wider
/// than the window.
inline void AddStrip(OverlayBatch& batch, int width, int height, std::initializer_list<Key> keys, const std::string& label, float alpha,
                     bool underLine)
{
    const PromptRow row = PlacePrompt(height, underLine);
    float scale = row.unit;
    const auto measure = [&]
    {
        float w = label.empty() ? 0.0f : std::round(OverlayBatch::TextWidth(label.c_str(), scale)) + 3.0f * KeyGap(scale);
        for (const Key& k : keys)
        {
            w += KeyWidth(k, scale) + 3.0f * KeyGap(scale);
        }
        return w - 3.0f * KeyGap(scale);
    };
    float whole = measure();
    if (whole > static_cast<float>(width) - 4.0f * row.pad)
    {
        scale = ScaleFor(1.0f);
        whole = measure();
    }
    const float side = 2.0f * row.pad;
    float x = std::round(0.5f * (static_cast<float>(width) - whole));
    const float y = std::round(row.top + 0.5f * (row.height - OverlayBatch::TextHeight(scale)));
    // the cream paper of the notebook: under the raised photos a white strip was lost on their white feet
    OverlayColor paper = ink::Paper(1.0f);
    paper.a = alpha;
    ink::AddSheet(batch, x - side, row.top, whole + 2.0f * side, row.height, std::max(2.0f, std::round(static_cast<float>(height) / 360.0f)), paper);
    if (!label.empty())
    {
        batch.AddText(x, y, scale, label.c_str(), ink::Pencil(alpha));
        x += std::round(OverlayBatch::TextWidth(label.c_str(), scale)) + 3.0f * KeyGap(scale);
    }
    for (const Key& k : keys)
    {
        AddKey(batch, x, y, scale, k, alpha);
        x += KeyWidth(k, scale) + 3.0f * KeyGap(scale);
    }
}

/// A tag in its place.
struct Tag
{
    float scale = 1.0f;
    float labelScale = 1.0f; ///< of the name: a dot smaller than the verb where that is still well read
    float x = 0.0f; ///< the sheet
    float y = 0.0f;
    float w = 0.0f;
    float h = 0.0f;
    float inner = 0.0f;  ///< from its edge to the words
    float keyTop = 0.0f; ///< the top of the words of the key's row; the label stands at y + inner
    bool right = true;   ///< right of its thing
    bool line = false;   ///< the pencil line to the thing is drawn: it would lie over her when the thing is behind her
};

/// The tag for `key` and `label` ("": none) at the point (px, py) of a window; `right`: the side it had in the frame before;
/// `floor`: it ends above this height (the words at the bottom).
inline Tag Place(float width, float height, const Key& key, const std::string& label, float px, float py, bool right, float floor)
{
    Tag t;
    t.scale = PlacePrompt(static_cast<int>(height), false).unit;
    const float letter = OverlayBatch::TextHeight(t.scale);
    t.inner = std::round(0.55f * letter);
    const float dot = std::max(1.0f, std::round(height / 420.0f)); // as PlacePrompt
    t.labelScale = ScaleFor(dot > 2.0f ? dot - 1.0f : dot);
    const float labelWide = label.empty() ? 0.0f : std::round(OverlayBatch::TextWidth(label.c_str(), t.labelScale));
    const float labelHigh = label.empty() ? 0.0f : std::round(OverlayBatch::TextHeight(t.labelScale) + 0.5f * letter);
    t.w = std::max(labelWide, KeyWidth(key, t.scale)) + 2.0f * t.inner;
    t.h = labelHigh + letter + 2.0f * t.inner;

    const float middle = 0.5f * width;
    const float hold = kSideHold * width;
    t.right = right ? px > middle - hold : px > middle + hold;
    const float margin = kMargin * height;
    const float reach = kReach * height;
    const float clear = kHerHalf * height;
    const float x = t.right ? std::max(px + reach, middle + clear) : std::min(px - reach, middle - clear) - t.w;
    t.x = std::round(std::clamp(x, margin, std::max(margin, width - margin - t.w)));
    const float lowest = std::max(margin, std::min(floor, height - margin) - t.h);
    t.y = std::round(std::clamp(py - 0.5f * t.h, margin, lowest));
    t.keyTop = t.y + t.inner + labelHigh;
    const bool inside = px >= t.x && px <= t.x + t.w && py >= t.y && py <= t.y + t.h;
    t.line = !inside && std::fabs(px - middle) >= kBodyHalf * height && px >= 0.0f && px <= width && py >= 0.0f && py <= height;
    return t;
}

inline void AddTag(OverlayBatch& batch, float height, const Tag& t, const Key& key, const std::string& label, float px, float py, float alpha)
{
    if (t.line)
    {
        const float edge = t.right ? t.x : t.x + t.w;
        const float at = std::clamp(py, t.y + 0.2f * t.h, t.y + 0.8f * t.h);
        const float line = std::max(1.0f, std::round(height / 540.0f));
        // white under the pencil: seen before a dark wall and a bright sky
        batch.AddLine(px, py, edge, at, 3.0f * line, ink::White(0.75f * alpha));
        batch.AddRect(std::round(px - 3.0f * line), std::round(py - 3.0f * line), 6.0f * line, 6.0f * line, ink::White(0.9f * alpha));
        batch.AddLine(px, py, edge, at, line, ink::Pencil(alpha));
        batch.AddRect(std::round(px - 2.0f * line), std::round(py - 2.0f * line), 4.0f * line, 4.0f * line, ink::Pencil(alpha));
    }
    AddCard(batch, t.x, t.y, t.w, t.h, height, alpha);
    if (!label.empty())
    {
        batch.AddText(t.x + t.inner, t.y + t.inner - std::round(0.1f * OverlayBatch::TextHeight(t.scale)), t.labelScale, label.c_str(), ink::Pencil(alpha));
    }
    AddKey(batch, t.x + t.inner, t.keyTop, t.scale, key, alpha);
}

/// The prompt on the screen: what is asked for this frame and what of it is there.
class Showing
{
  public:
    /// `want`: the prompt of this frame; `at`: the point of its thing, null for a prompt at the bottom; `down`: its key is held.
    void Update(float dt, const prompt::Shown& want, const Vec3* at, bool down)
    {
        const std::string label = want.label != nullptr && want.label[0] != '\0' ? text::Say(want.label) : "";
        const bool same = want.kind == m_kind && label == m_label && (at != nullptr) == m_hasPoint && (at == nullptr || !Leaps(*at));
        if (same)
        {
            m_in = m_kind == prompt::Kind::Count ? 0.0f : std::min(1.0f, m_in + dt / kInSeconds); // nothing takes no time to go
        }
        else
        {
            m_in = std::max(0.0f, m_in - dt / kOutSeconds);
            if (m_in <= 0.0f)
            {
                m_kind = want.kind;
                m_label = label;
                m_hasPoint = at != nullptr;
                m_down = 0.0f;
            }
        }
        if ((same || m_in <= 0.0f) && at != nullptr)
        {
            m_at = *at;
        }
        if (same)
        {
            m_strength = want.alpha;
        }
        m_down = down && m_kind != prompt::Kind::Count ? 1.0f : std::max(0.0f, m_down - dt / kDownSeconds);
    }

    prompt::Kind Kind() const
    {
        return m_kind;
    }

    /// 0 .. 1: how much of it is there.
    float Alpha() const
    {
        return m_kind == prompt::Kind::Count ? 0.0f : m_in * m_strength;
    }

    bool HasPoint() const
    {
        return m_hasPoint;
    }

    const Vec3& At() const
    {
        return m_at;
    }

    /// Draws it. (px, py): its point in the window, when it has one that is in the picture (`seen`); else it stands at the bottom.
    /// `open`: nothing stands before the point; else no line ends on what hides it.
    void Draw(OverlayBatch& batch, int width, int height, bool seen, bool open, float px, float py, float floor, bool underLine)
    {
        const float alpha = Alpha();
        if (alpha <= 0.0f)
        {
            return;
        }
        const prompt::Text words = prompt::TextOf(m_kind);
        const Key key{words.key, words.verb, m_down};
        if (!m_hasPoint || !seen)
        {
            AddStrip(batch, width, height, {key}, m_label, alpha, underLine);
            return;
        }
        Tag t = Place(static_cast<float>(width), static_cast<float>(height), key, m_label, px, py, m_right, floor);
        m_right = t.right;
        t.line = t.line && open;
        AddTag(batch, static_cast<float>(height), t, key, m_label, px, py, alpha);
    }

  private:
    bool Leaps(const Vec3& to) const
    {
        const float x = to.x - m_at.x;
        const float y = to.y - m_at.y;
        const float z = to.z - m_at.z;
        return x * x + y * y + z * z > kLeap * kLeap;
    }

    prompt::Kind m_kind = prompt::Kind::Count;
    std::string m_label;
    Vec3 m_at{};
    float m_in = 0.0f;
    float m_strength = 1.0f;
    float m_down = 0.0f;
    bool m_hasPoint = false;
    bool m_right = true;
};

} // namespace dl::prompttag
