#pragma once

// ParallelFor.h - the same work for every number from 0 to count - 1, shared among a few threads; back when all of it is done.
// For:     work at load time whose pieces do not touch each other, as pictures to decode (render/TextureCache.h Prepare).
// Sharing: each thread takes the next number that is left (one atomic counter). WHY not equal parts: the pieces differ in length, one
//          picture of 4 million pixels against one of 64, and with equal parts all would wait for the thread that got the long ones.
// The caller works too, so with one processor (or one piece) no thread is started at all.
// `work` runs on several threads at once: it writes only what belongs to its own number, does not throw, and does not touch Direct3D's
// immediate context.
// Rejected: a pool that lives as long as the game, because the frame itself has no work for it; starting a thread takes well under 0.1 ms
//          beside pictures of 5 to 50 ms.
#include <algorithm>
#include <atomic>
#include <cstddef>
#include <thread>
#include <vector>

namespace dl
{

inline constexpr unsigned kMostThreads = 8; ///< more gain nothing: the memory is then the limit, and the system keeps room for others

template <typename Work> void ParallelFor(std::size_t count, const Work& work, unsigned threads = std::thread::hardware_concurrency())
{
    std::atomic<std::size_t> next{0};
    const auto run = [&]
    {
        for (std::size_t i = next.fetch_add(1); i < count; i = next.fetch_add(1))
        {
            work(i);
        }
    };
    const std::size_t all = std::min<std::size_t>(count, std::clamp(threads, 1u, kMostThreads)); // 0: the system does not know
    std::vector<std::jthread> others; // each waits for its thread as it goes, so no path out of here leaves one running
    for (std::size_t i = 1; i < all; ++i)
    {
        others.emplace_back(run);
    }
    run();
}

} // namespace dl
