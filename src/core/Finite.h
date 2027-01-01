// Finite.h - are numbers fit to be drawn: asked of what the processor poses, before the GPU has it.
// WHY: one joint or one point of cloth that is no number puts a vertex nowhere, and a triangle from nowhere can hold the GPU until Windows takes the device
//      away from every program (docs/ARCHITECTURE.md, A lost device). The picture of the last frame is a small fault beside that.
#pragma once

#include <bit>
#include <cstddef>
#include <cstdint>

namespace dl
{

/// UNITS: metres, for a place; the parts of a turn are at most 1. The island is 200 m wide.
inline constexpr float kFarthestDrawn = 1048576.0f;

/// True when all `count` numbers are between -kFarthestDrawn and kFarthestDrawn. Without its sign a float orders as its bits do, and those of the infinities
/// and of every NaN are greater than those of any number: one comparison of whole numbers finds all three.
inline bool FitToDraw(const float* numbers, std::size_t count)
{
    constexpr std::uint32_t kMost = std::bit_cast<std::uint32_t>(kFarthestDrawn);
    std::uint32_t bad = 0;
    for (std::size_t i = 0; i < count; ++i)
    {
        bad |= (std::bit_cast<std::uint32_t>(numbers[i]) & 0x7fffffffu) > kMost ? 1u : 0u;
    }
    return bad == 0;
}

} // namespace dl
