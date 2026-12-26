// Deeds.h - what the traveller does with her hands or on a ladder, as the motion graph knows it (data/motion/player.graph, `act`).
// WHY numbers from 4 on: 1 to 3 are the small acts of a still body (render/Attention.h), and the graph asks for both by the one name.
#pragma once

namespace dl
{

enum class Deed
{
    None = 0,
    Tie = 4,      ///< both hands to a knot; asked for in one frame, as are the next three
    Knock = 5,    ///< at a closed door
    Hang = 6,     ///< the lamp in her right hand onto a hook
    TakeLamp = 7, ///< the lamp up from a stone 0.45 m high
    Wind = 8,     ///< at a crank, as long as it is asked for: `drive` is the crank's turn
    Climb = 9,    ///< on a ladder, as long as it is asked for: `drive` is her height over its foot by two rungs
};

} // namespace dl
