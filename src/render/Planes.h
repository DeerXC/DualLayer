// Planes.h - the near and the far plane of the one projection of the program (render/Projection.h), apart from it so that
//            what needs only the two numbers does not need DirectXMath: the logic tests, built with g++ on Linux, check the
//            copy of them in shaders/reflect.hlsli against these.
// UNITS:     metres. The near plane must stay well above 0: depth precision is spent mostly close to it. The far plane
//            holds the whole map and the beacon from any place in it.
#pragma once

namespace dl
{

constexpr float kNearPlane = 0.1f;  // UNITS: metres
constexpr float kFarPlane = 300.0f; // UNITS: metres

// The two planes of the map of the cover, the town seen from straight above (render/ModelsShadow.cpp DrawCoverMap): the height of the
// near one, over the lighthouse, and the way down to the far one, under the bed of the sea. KEEP IN SYNC: COVER_TOP and COVER_DEEP in
// shaders/rain.hlsli (tests/test_style.cpp checks).
constexpr float kCoverTop = 120.0f;  // UNITS: metres
constexpr float kCoverDeep = 160.0f; // UNITS: metres

} // namespace dl
