// LastPhoto.h - the photos of the finale and the ending in time (docs/DESIGN.md 5.2, 5.4): those of the tin box that turn white
// one after the other, and the last one, which comes up from the bare paper, makes way for the page of the list and is laid on it.
// The steps of data/beats.tsv start each clock; what is drawn from the numbers is app/TownSessionEnding.cpp.
// Plain C++, no Windows: tested without a window (tests/test_lastphoto.cpp).
#pragma once

#include <algorithm>
#include <string>

namespace dl
{

class LastPhoto
{
  public:
    static constexpr float kInEach = 0.09f;      ///< UNITS: seconds between two photos that come into the row
    static constexpr float kInSeconds = 0.5f;    ///< UNITS: seconds one of them takes
    static constexpr float kWhiteAfter = 1.3f;   ///< UNITS: seconds from the first one coming in to the first one turning white: all nine are in
    static constexpr float kWhiteEach = 0.38f;   ///< UNITS: seconds between two photos that turn white
    static constexpr float kWhiteSeconds = 1.6f; ///< UNITS: seconds one of them takes
    static constexpr float kDevelop = 5.0f;      ///< UNITS: seconds the last photo takes to come up. TUNE: 4 .. 8
    static constexpr float kPageUp = 1.4f;       ///< UNITS: seconds the page takes to come up; the photo goes aside as it does
    static constexpr float kReadList = 3.5f;     ///< UNITS: seconds the list is alone: the ring round Sora is drawn in the first 1.5, then two to see it. TUNE: 3 .. 5
    static constexpr float kLayDown = 1.2f;      ///< UNITS: seconds the photo then takes to lie down on it

    /// The row of the tin box's photos is on the picture from now on, or off it again.
    void ShowRow(bool shown)
    {
        m_row = shown ? 0.0f : -1.0f;
    }

    /// The last photo is in the file `picture` and begins to develop.
    void Take(const std::string& picture)
    {
        m_picture = picture;
        m_developing = 0.0f;
    }

    /// The page of the list begins to come up under it.
    void LayOnPage()
    {
        m_page = 0.0f;
    }

    void Update(float dt)
    {
        for (float* clock : {&m_row, &m_developing, &m_page})
        {
            *clock = *clock < 0.0f ? *clock : *clock + dt;
        }
    }

    bool RowShown() const
    {
        return m_row >= 0.0f;
    }
    /// 0 .. 1: how far photo `i` of the row has come in.
    float In(int i) const
    {
        return Part(m_row - kInEach * static_cast<float>(i), kInSeconds);
    }
    /// 0 .. 1: how white photo `i` of the row is.
    float White(int i) const
    {
        return Part(m_row - kWhiteAfter - kWhiteEach * static_cast<float>(i), kWhiteSeconds);
    }

    /// The file of the last photo; empty while there is none.
    const std::string& Picture() const
    {
        return m_picture;
    }
    /// 0 .. 1: how far it has come up.
    float Developed() const
    {
        return Part(m_developing, kDevelop);
    }

    bool PageShown() const
    {
        return m_page >= 0.0f;
    }
    /// UNITS: seconds since the page was up: the ring round the last name is drawn from here on, in sight.
    float PageSeconds() const
    {
        return std::max(m_page - kPageUp, 0.0f);
    }
    /// 0 .. 1: how far the page is up and the photo out of its way, and, once the list was seen, how far the photo lies on it.
    float PageUp() const
    {
        return Part(m_page, kPageUp);
    }
    float Laid() const
    {
        return Part(m_page - kPageUp - kReadList, kLayDown);
    }

  private:
    static float Part(float seconds, float whole)
    {
        return std::clamp(seconds / whole, 0.0f, 1.0f);
    }

    // UNITS: seconds since each began; negative: it has not
    float m_row = -1.0f;
    float m_developing = -1.0f;
    float m_page = -1.0f;
    std::string m_picture;
};

} // namespace dl
