// shipped_town.h - the town file that the game loads (data/town.dlt, python tools/dlmap.py build), read once by a test that asks for it, so
//                  the test looks at what is played and not at a copy.
// Use:   Town() after #include "shipped_town.h". When the file does not load the reason is printed and the town is empty: the checks on it fail.
#pragma once

#include "scene/Town.h"

#include <cstdio>
#include <string>

inline const dl::town::TownData& Town()
{
    static dl::town::TownData data;
    static bool loaded = false;
    if (!loaded)
    {
        std::string error;
        loaded = data.Load(dl::town::kPath, error);
        if (!loaded)
        {
            std::printf("  cannot load %s: %s\n", dl::town::kPath, error.c_str());
        }
    }
    return data;
}
