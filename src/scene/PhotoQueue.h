// PhotoQueue.h - which live photo to draw again, one a frame (docs/DESIGN.md 12.1, 3.13).
// Why:   a photo shows its moment with the props as they are now (the bunting retied, the cart moved), so a change of
//        state can change what a photo shows. Drawing one photo costs about 3 ms; drawing all ten when the album opens
//        would stall about 30 ms. So the photos whose state changed wait in a queue, and one is drawn each frame.
// Rules: a photo waits while the state it shows (its key) differs from the state it was last drawn with, and every
//        photo waits before its first drawing. They are drawn in the order they began to wait; a photo on the screen
//        now (the one lifted in the hand, the viewfinder's) goes first when it waits. A key that comes back to the
//        drawn one ends the wait, with nothing drawn.
// Use:   each frame (or at least on the return to the night) Update with every photo's key; then draw Next() if it is
//        not -1, and say Drawn of it with the key it was drawn with. A key that changed after it was taken leaves the
//        photo waiting. After a lost device (render/PhotoTargets.h Remake) Reset with the count: every photo waits
//        again, for its texture is blank.
// Plain C++, no Windows: tested without a window (tests/test_photo.cpp).
#pragma once

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <string_view>
#include <vector>

namespace dl::photo
{

/// A number for the text that says what a photo shows (its moment and the props it sees): equal texts give equal
/// numbers, and a change of one letter a different one. FNV-1a of 64 bits: a few lines, and with ten photos the
/// chance that two states give one number is about 1 in 10^18.
inline std::uint64_t StateKey(std::string_view text)
{
    std::uint64_t h = 14695981039346656037ull;
    for (char c : text)
    {
        h ^= static_cast<unsigned char>(c);
        h *= 1099511628211ull;
    }
    return h;
}

class PhotoQueue
{
  public:
    /// `count` photos, none drawn yet: all wait, in their order.
    explicit PhotoQueue(int count = 0)
    {
        Reset(count);
    }

    void Reset(int count)
    {
        const std::size_t n = static_cast<std::size_t>(std::max(count, 0));
        m_key.assign(n, 0);
        m_drawnKey.assign(n, 0);
        m_everDrawn.assign(n, false);
        m_waiting.clear();
        for (std::size_t i = 0; i < n; ++i)
        {
            m_waiting.push_back(static_cast<int>(i));
        }
    }

    /// The key of every photo now. A photo whose key differs from its drawn one joins the end of the queue (where it
    /// is not in it already); one that waited for a key that came back to its drawn one leaves the queue. A list of
    /// another length starts over, every photo waiting.
    void Update(const std::vector<std::uint64_t>& keys)
    {
        if (keys.size() != m_key.size())
        {
            Reset(static_cast<int>(keys.size()));
        }
        m_key = keys;
        for (std::size_t i = 0; i < m_key.size(); ++i)
        {
            const int photo = static_cast<int>(i);
            const bool stale = !m_everDrawn[i] || m_drawnKey[i] != m_key[i];
            const auto at = std::find(m_waiting.begin(), m_waiting.end(), photo);
            if (stale && at == m_waiting.end())
            {
                m_waiting.push_back(photo);
            }
            else if (!stale && at != m_waiting.end())
            {
                m_waiting.erase(at);
            }
        }
    }

    /// The photo to draw this frame: `shown` (a photo on the screen now, or -1) when it waits, else the one that has
    /// waited longest; -1 when none waits.
    int Next(int shown = -1) const
    {
        if (Waiting(shown))
        {
            return shown;
        }
        return m_waiting.empty() ? -1 : m_waiting.front();
    }

    /// `photo` was drawn showing the state `key`. It waits no more when that is its key of the last Update, and
    /// goes on waiting when an Update since has changed it. A photo that does not wait is left as it is.
    void Drawn(int photo, std::uint64_t key)
    {
        const auto at = std::find(m_waiting.begin(), m_waiting.end(), photo);
        if (at == m_waiting.end())
        {
            return;
        }
        const std::size_t i = static_cast<std::size_t>(photo);
        m_drawnKey[i] = key;
        m_everDrawn[i] = true;
        if (key == m_key[i])
        {
            m_waiting.erase(at);
        }
    }

    bool Waiting(int photo) const
    {
        return std::find(m_waiting.begin(), m_waiting.end(), photo) != m_waiting.end();
    }

    int WaitingCount() const
    {
        return static_cast<int>(m_waiting.size());
    }

  private:
    std::vector<std::uint64_t> m_key;      ///< the key of each photo at the last Update
    std::vector<std::uint64_t> m_drawnKey; ///< the key each was last drawn with
    std::vector<bool> m_everDrawn;
    std::vector<int> m_waiting;            ///< the photos that wait, the longest first
};

} // namespace dl::photo
