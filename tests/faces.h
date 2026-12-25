// faces.h - a test of a layout, run with both ways the Japanese is drawn: the dots, and the smooth letters of data/font.tsv, which have
// widths of their own and are never lower than 16 pixels (render/OverlayBatch.h).
// Use:   InBothFaces([&] { TestLayout(pages); });
// Plain C++, no Windows.
#pragma once

#include "check.h"
#include "render/OverlayBatch.h"

#include <fstream>
#include <vector>

template <class Test> void InBothFaces(Test test)
{
    const dl::Face before = dl::OverlayBatch::FaceNow();
    dl::OverlayBatch::SetFace(dl::Face::Dot12);
    dl::OverlayBatch::SetSmooth({});
    test();
    std::ifstream list(dl::font12::kAdvancesPath);
    const std::vector<float> advances = dl::font12::ReadAdvances(list);
    CHECK(!advances.empty());
    const int failed = g_failed;
    dl::OverlayBatch::SetSmooth(advances);
    test();
    if (g_failed > failed)
    {
        std::printf("  (these with the smooth letters)\n");
    }
    dl::OverlayBatch::SetSmooth({});
    dl::OverlayBatch::SetFace(before);
}
