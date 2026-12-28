// PhotoFan.h - the instant photos in Nagi's hand during a talk (docs/DESIGN.md 3.11): raised from the bottom of the screen as a fan of
// cards, one chosen, turned over, shown. What a photo makes the other person say is scene/TalkPlay.h.
// Cards:   the ten photos in their order stay where they are and the chosen one lifts out of the fan, upright. Rejected: a row that
//          scrolls under a fixed place, because a photo then has no place in the hand to remember it by.
// Text:    the overlay writes level text only, so the number and the back are on the upright card alone.
// Showing: the fan sinks while the photo flies to the middle, stays kHold (the other one looks at it, a beat), and falls back as the
//          answer is said: Update gives the photo's place in the album in that frame.
// Space:   screen pixels, (0, 0) the top left, +y down. Plain C++, no Windows: tested without a window (tests/test_photofan.cpp).
// UNITS:   pixels, seconds, radians (a positive angle turns to the right).
#pragma once

#include "render/OverlayBatch.h"
#include "render/Subtitle.h"
#include "scene/NotebookPages.h"

#include <algorithm>
#include <cmath>
#include <string>
#include <vector>

namespace dl::photofan
{

inline constexpr float kRise = 0.18f;   ///< UNITS: seconds the fan takes to come up or to sink
inline constexpr float kSlide = 14.0f;  ///< UNITS: 1/s: how fast the lift goes over to a new card
inline constexpr float kFlight = 0.30f; ///< UNITS: seconds from the hand to the middle, and back down
inline constexpr float kHold = 0.80f;   ///< UNITS: seconds in the middle before the answer

inline constexpr float kCardHeight = 0.24f; ///< of the window's height
inline constexpr float kGrow = 1.9f;        ///< the card in the middle, times its size in the hand

struct Card
{
    float x = 0.0f; ///< the centre
    float y = 0.0f;
    float w = 0.0f;
    float h = 0.0f;
    float angle = 0.0f;
};

inline float Ease(float t)
{
    t = std::clamp(t, 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

/// Card `i` of `count` in a fan that is `up` (0 .. 1) in a window of `width` x `height`, with the lift at the card `at`: a card that
/// is `at` is out of the fan and upright, and the others move aside for it, so that its neighbours stay in sight.
inline Card CardInHand(int i, int count, float at, float up, float width, float height)
{
    const float beside = std::clamp(static_cast<float>(i) - at, -1.0f, 1.0f);
    const float lift = 1.0f - std::fabs(beside);
    Card c;
    c.h = height * kCardHeight * (1.0f + 0.2f * lift);
    c.w = c.h * subtitle::kCardAspect;
    const float off = static_cast<float>(i) - 0.5f * static_cast<float>(count - 1);
    const float gap = std::min(0.62f * height * kCardHeight * subtitle::kCardAspect, 0.9f * width / static_cast<float>(std::max(count, 1)));
    c.x = 0.5f * width + (off + 0.3f * beside) * gap;
    c.y = height * (0.905f + 0.0035f * off * off * (1.0f - lift) - 0.10f * lift + 0.45f * (1.0f - Ease(up)));
    c.angle = 0.045f * off * (1.0f - lift);
    return c;
}

/// The card shown: `part` 0 in the hand (`from`), 1 in the middle.
inline Card CardShown(const Card& from, float part, float width, float height)
{
    const float t = Ease(part);
    Card c;
    c.h = from.h + (height * kCardHeight * kGrow - from.h) * t;
    c.w = c.h * subtitle::kCardAspect;
    c.x = from.x + (0.5f * width - from.x) * t;
    c.y = from.y + (0.42f * height - from.y) * t;
    return c;
}

class Fan
{
  public:
    /// The fan comes up with the photo chosen last. `count` photos; none: nothing happens.
    void Raise(int count)
    {
        if (count > 0 && m_shown < 0.0f)
        {
            m_count = count;
            m_chosen = std::min(m_chosen, count - 1);
            m_at = static_cast<float>(m_chosen);
            m_raised = true;
            m_back = false;
        }
    }
    void PutAway()
    {
        m_raised = false;
    }
    /// The next photo to the right (+1) or the left (-1); the fan ends at its first and last card.
    void Choose(int step)
    {
        const int to = std::clamp(m_chosen + step, 0, std::max(m_count - 1, 0));
        m_back = m_back && to == m_chosen;
        m_chosen = to;
    }
    void TurnOver()
    {
        m_back = !m_back;
    }
    /// The chosen photo is shown to the other person. False when the fan is not up.
    bool Show()
    {
        if (!m_raised)
        {
            return false;
        }
        m_raised = false;
        m_back = false;
        m_shown = 0.0f;
        return true;
    }
    /// The talk is over: everything goes, a photo on its way too.
    void Drop()
    {
        m_raised = false;
        m_shown = -1.0f;
    }

    /// Once a frame. The index of the photo when the other person answers it, in that one frame; -1 otherwise.
    int Update(float dt)
    {
        m_up = std::clamp(m_up + (m_raised ? dt : -dt) / kRise, 0.0f, 1.0f);
        m_at += (static_cast<float>(m_chosen) - m_at) * (1.0f - std::exp(-kSlide * dt));
        if (m_shown < 0.0f)
        {
            return -1;
        }
        const float before = m_shown;
        m_shown += dt;
        const bool answer = before < kFlight + kHold && m_shown >= kFlight + kHold;
        if (m_shown >= 2.0f * kFlight + kHold)
        {
            m_shown = -1.0f;
        }
        return answer ? m_chosen : -1;
    }

    /// The fan is in the player's hands: the keys are its.
    bool Raised() const
    {
        return m_raised;
    }
    /// A photo is on its way to the other person or before them; the talk waits.
    bool Showing() const
    {
        return m_shown >= 0.0f && m_shown < kFlight + kHold;
    }
    bool OnScreen() const
    {
        return m_up > 0.0f || m_shown >= 0.0f;
    }
    int Chosen() const
    {
        return m_chosen;
    }
    bool Back() const
    {
        return m_back;
    }

    void Draw(OverlayBatch& batch, const std::vector<pages::AlbumPhoto>& photos, float width, float height) const
    {
        const int count = std::min(m_count, static_cast<int>(photos.size()));
        for (int i = 0; i < count && m_up > 0.0f; ++i)
        {
            if (i != m_chosen)
            {
                Paint(batch, photos[static_cast<std::size_t>(i)], CardInHand(i, count, m_at, m_up, width, height), false, false);
            }
        }
        if (m_chosen >= count)
        {
            return;
        }
        const pages::AlbumPhoto& photo = photos[static_cast<std::size_t>(m_chosen)];
        if (m_shown >= 0.0f)
        {
            const bool falls = m_shown > kFlight + kHold;
            // away from the hand it left, back down below the edge
            const Card hand = CardInHand(m_chosen, count, static_cast<float>(m_chosen), falls ? 0.0f : 1.0f, width, height);
            const float part = falls ? 1.0f - (m_shown - kFlight - kHold) / kFlight : m_shown / kFlight;
            Paint(batch, photo, CardShown(hand, part, width, height), false, true);
        }
        else if (m_up > 0.0f)
        {
            Paint(batch, photo, CardInHand(m_chosen, count, m_at, m_up, width, height), m_back,
                  std::fabs(static_cast<float>(m_chosen) - m_at) < 0.02f);
        }
    }

  private:
    int m_count = 0;
    int m_chosen = 0;
    float m_at = 0.0f; ///< the card the lift is at, on its way to the chosen one
    float m_up = 0.0f; ///< 0 .. 1
    bool m_raised = false;
    bool m_back = false;
    float m_shown = -1.0f; ///< UNITS: seconds since the photo left the hand; negative: none is shown

    friend void DrawInRow(OverlayBatch& batch, const pages::AlbumPhoto& photo, int i, int count, float faded, float width, float height, float in);
    friend void DrawLast(OverlayBatch& batch, const pages::AlbumPhoto& photo, float shown, float width, float height, float aside, float laid, const subtitle::Box& place);
    friend void DrawRecalled(OverlayBatch& batch, const pages::AlbumPhoto& photo, float up, float width, float height);
    friend void DrawFading(OverlayBatch& batch, const pages::AlbumPhoto& photo, float faded, float width, float height);

    /// `faded`: 0 the picture as it is, 1 the bare paper.
    static void Paint(OverlayBatch& batch, const pages::AlbumPhoto& photo, const Card& c, bool back, bool words, float faded = 0.0f)
    {
        const OverlayColor pencil{0.25f, 0.25f, 0.28f, 1.0f};
        batch.AddTilted(c.x + 0.02f * c.w, c.y + 0.02f * c.w, c.w, c.h, c.angle, "", {0.0f, 0.0f, 0.0f, 0.35f}); // its shadow
        batch.AddTilted(c.x, c.y, c.w, c.h, c.angle, "",
                        back ? OverlayColor{0.86f, 0.84f, 0.79f, 1.0f} : OverlayColor{0.97f, 0.96f, 0.92f, 1.0f}); // the paper
        const float scale = subtitle::DotScale(std::max(1.0f, std::round(c.h / (back ? 110.0f : 170.0f)))); // Sora writes large
        const float row = OverlayBatch::TextHeight(scale);
        if (back)
        {
            batch.AddTilted(c.x, c.y, 0.90f * c.w, c.h - 0.10f * c.w, c.angle, "", {0.90f, 0.885f, 0.84f, 1.0f}); // the field to write on
            const std::size_t cells = static_cast<std::size_t>(std::max(4.0f, std::floor(0.88f * c.w / OverlayBatch::CellWidth(scale))));
            const std::vector<std::string> rows = WrapText(photo.back.empty() ? "?" : photo.back, cells);
            float y = std::round(c.y - 0.5f * 1.4f * row * static_cast<float>(rows.size()));
            for (const std::string& r : rows)
            {
                if (words)
                {
                    batch.AddText(std::round(c.x - 0.5f * OverlayBatch::TextWidth(r.c_str(), scale)), y, scale, r.c_str(), pencil);
                }
                y += std::round(1.4f * row);
            }
            return;
        }
        // the picture: a square, the paper's border narrow on three sides
        const float side = 0.88f * c.w;
        const float up = 0.5f * c.h - 0.06f * c.w - 0.5f * side; // its centre over the card's, turned with the card
        const float px = c.x + up * std::sin(c.angle);
        const float py = c.y - up * std::cos(c.angle);
        const bool noon = !photo.id.empty() && photo.id[0] == 'N';
        const OverlayColor plain = noon ? OverlayColor{0.78f, 0.76f, 0.66f, 1.0f} : OverlayColor{0.80f, 0.56f, 0.40f, 1.0f};
        OverlayColor tint = photo.picture.empty() ? plain : OverlayColor{};
        tint.a *= 1.0f - faded;
        batch.AddTilted(px, py, side, side, c.angle, photo.picture, tint);
        if (words)
        {
            const float top = c.y - 0.5f * c.h + 0.06f * c.w + side;
            const float y = std::round(0.5f * (top + c.y + 0.5f * c.h - row));
            batch.AddText(std::round(c.x - 0.5f * OverlayBatch::TextWidth(photo.label.c_str(), scale)), y, scale, photo.label.c_str(), pencil);
        }
    }
};

/// The photo she is in, at the lower right, its picture gone by `faded` (0 .. 1) as Sora's sight falls on her (DESIGN 3.15). It rises
/// within the first fifth of the fade.
inline void DrawFading(OverlayBatch& batch, const pages::AlbumPhoto& photo, float faded, float width, float height)
{
    Card c;
    c.h = 0.30f * height;
    c.w = c.h * subtitle::kCardAspect;
    c.x = width - 0.70f * c.w;
    c.y = height * (0.76f + 0.45f * (1.0f - Ease(5.0f * faded)));
    c.angle = 0.06f;
    Fan::Paint(batch, photo, c, false, false, std::clamp(faded, 0.0f, 1.0f));
}

/// The photo she thinks of as she speaks (DESIGN 3.13), at the lower right beside the line, its hour under it; `up` 0 below the edge .. 1.
inline void DrawRecalled(OverlayBatch& batch, const pages::AlbumPhoto& photo, float up, float width, float height)
{
    Card c;
    c.h = 0.42f * height;
    c.w = c.h * subtitle::kCardAspect;
    c.x = width - 0.62f * c.w;
    c.y = height * (0.72f + 0.55f * (1.0f - Ease(up)));
    Fan::Paint(batch, photo, c, false, true);
}

/// Photo `i` of `count` laid in a row over the picture as the miracle ends, its picture gone by `faded` (DESIGN 5.2, 5.3).
/// `in`: from over the upper edge (0) to its place (1).
inline void DrawInRow(OverlayBatch& batch, const pages::AlbumPhoto& photo, int i, int count, float faded, float width, float height, float in = 1.0f)
{
    Card c;
    c.h = std::min(0.26f * height, 0.84f * width / (static_cast<float>(std::max(count, 1)) * 1.12f * subtitle::kCardAspect));
    c.w = c.h * subtitle::kCardAspect;
    const float off = static_cast<float>(i) - 0.5f * static_cast<float>(count - 1);
    c.x = 0.5f * width + 1.12f * c.w * off;
    c.y = 0.17f * height + 0.02f * height * ((i % 2) == 0 ? 1.0f : -1.0f);
    c.angle = 0.03f * ((i % 3) == 0 ? 1.0f : -1.0f);
    c.y -= (1.0f - Ease(in)) * (c.y + 0.6f * c.h);
    Fan::Paint(batch, photo, c, false, false, faded);
}

/// Where the last photo is (DESIGN 5.4): in the middle of the picture, `aside` (0 .. 1) out of it over its right edge, and `laid` (0 .. 1) from there
/// into the lower right corner of `place`, the part of the page without a name (notepage::BareCorner).
inline Card LastCard(float width, float height, float aside, float laid, const subtitle::Box& place)
{
    Card c;
    c.h = 0.70f * height;
    c.w = c.h * subtitle::kCardAspect;
    c.x = 0.5f * width;
    c.y = 0.42f * height;
    c.angle = -0.02f;
    c.x += (width + 0.6f * c.w - c.x) * Ease(aside);
    const float t = Ease(laid);
    const float lies = 0.92f * std::min(place.h, place.w / subtitle::kCardAspect); // it leans, so it needs a little more than its own size
    c.h += (lies - c.h) * t;
    c.w = c.h * subtitle::kCardAspect;
    c.x += (place.x + place.w - 0.54f * c.w - c.x) * t;
    c.y += (place.y + place.h - 0.54f * c.h - c.y) * t;
    c.angle += 0.06f * t; // as something laid down by hand
    return c;
}

/// The last photo, its picture come up by `shown`. It keeps the middle square of the screen's picture.
inline void DrawLast(OverlayBatch& batch, const pages::AlbumPhoto& photo, float shown, float width, float height, float aside = 0.0f, float laid = 0.0f, const subtitle::Box& place = {})
{
    const Card c = LastCard(width, height, aside, laid, place);
    Fan::Paint(batch, photo, c, false, false, 1.0f - std::clamp(shown, 0.0f, 1.0f));
}

} // namespace dl::photofan
