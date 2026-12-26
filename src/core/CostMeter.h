#pragma once

// CostMeter.h - what the parts of a frame cost, as the last few seconds show it: RecentTimes, the median of the last frames of one
//               part, and CostMeter, the parts of a frame on the CPU (those on the GPU: render/GpuTimer.h, which keeps its times the same way).
// Median:  a frame that waited for another program costs many times a normal one, and a mean carries it for a second. Half of all frames would have to
//          be such before the median moves, so two runs of one program agree while the computer is at work on something else.
// Use:     Begin / End round a part, or a CostScope, any number of times in a frame (they add up), then EndFrame once.
// Main thread only. Plain C++: tested without a window (tests/test_core.cpp).
#include <algorithm>
#include <array>
#include <chrono>
#include <cstddef>

namespace dl
{

/// UNITS: milliseconds. The times of one part in the last kKept frames.
class RecentTimes
{
  public:
    static constexpr std::size_t kKept = 240; ///< UNITS: frames: one to four seconds

    void Add(float ms)
    {
        m_times[m_next] = ms;
        m_next = (m_next + 1) % kKept;
        m_count = std::min(m_count + 1, kKept);
    }
    /// The time that half of the kept frames stay under; 0 before the first.
    float Median() const
    {
        if (m_count == 0)
        {
            return 0.0f;
        }
        std::array<float, kKept> sorted = m_times; // a copy: the order of the ring says which is the oldest
        const auto middle = sorted.begin() + static_cast<std::ptrdiff_t>(m_count / 2);
        std::nth_element(sorted.begin(), middle, sorted.begin() + static_cast<std::ptrdiff_t>(m_count));
        return *middle;
    }

  private:
    std::array<float, kKept> m_times{};
    std::size_t m_next = 0;
    std::size_t m_count = 0;
};

class CostMeter
{
  public:
    enum Part
    {
        kFrame = 0, ///< all the game does in a frame, without the wait for the screen
        kPlay,      ///< the scenes, the camera and the sounds
        kBody,      ///< the walking body and what its hands do
        kFigure,    ///< Nagi's pose: the clips, the feet, the skirt, the hair
        kPeople,    ///< everybody else's
        kDraw,      ///< the draw calls of the picture
        kHud,       ///< the words, the prompts, the notebook and the map
        kPartCount
    };
    static constexpr std::array<const char*, kPartCount> kNames = {"cpu", "play", "body", "figure", "people", "draw", "words"};

    void Begin(Part part)
    {
        m_begun[part] = Clock::now();
    }
    void End(Part part)
    {
        m_sum[part] += std::chrono::duration<float, std::milli>(Clock::now() - m_begun[part]).count();
    }
    /// The sums of this frame join the last ones, and the next frame starts at 0.
    void EndFrame()
    {
        for (std::size_t p = 0; p < kPartCount; ++p)
        {
            m_recent[p].Add(m_sum[p]);
        }
        m_sum = {};
    }
    float Ms(Part part) const
    {
        return m_recent[part].Median();
    }

  private:
    using Clock = std::chrono::steady_clock;
    std::array<Clock::time_point, kPartCount> m_begun{};
    std::array<float, kPartCount> m_sum{};
    std::array<RecentTimes, kPartCount> m_recent{};
};

/// Begins a part when made and ends it when it goes out of scope.
class CostScope
{
  public:
    CostScope(CostMeter& meter, CostMeter::Part part) : m_meter(meter), m_part(part)
    {
        m_meter.Begin(m_part);
    }
    ~CostScope()
    {
        m_meter.End(m_part);
    }
    CostScope(const CostScope&) = delete;
    CostScope& operator=(const CostScope&) = delete;

  private:
    CostMeter& m_meter;
    CostMeter::Part m_part;
};

} // namespace dl
