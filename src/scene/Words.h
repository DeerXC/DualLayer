// Words.h - the fixed words of the screen, in English, in one place: the lines of a refusal, the labels of the HUD and
// of the map. The prompts have their own table (scene/Prompts.h TextOf); the lines of things are data of the town file.
// Why here: the screen says every line in the language of the game (core/Text.h), and tests/test_text.cpp checks that
//            each has its Japanese. A word that is written where it is used could be missed; kAll lists every one.
// Keys (E, TAB, M, J) are not words: they are the keys of the keyboard and stay as they are.
// Plain data, no Windows, no Direct3D.
#pragma once

namespace dl::words
{

// what a refusal says (app/TownSession.cpp, scene/Things.h)
inline constexpr const char* kLanternBehind = "THE LANTERN IS BACK THERE"; ///< a switch, for want of the lantern
inline constexpr const char* kPutItDown = "PUT IT DOWN FIRST";            ///< a switch while a big thing is carried
inline constexpr const char* kInTheAir = "FEET ON THE GROUND FIRST";      ///< a switch in a jump or a fall
inline constexpr const char* kNoPlace = "NO PLACE FOR IT HERE";           ///< E with a big thing and no free slot in reach
inline constexpr const char* kHandsFull = "HANDS FULL";                   ///< a take while the hands hold a paper

// the HUD (render/Hud.h)
inline constexpr const char* kHolding = "HOLDING:";                  ///< before the name of what the hands hold
inline constexpr const char* kNotebookUnread = "J NOTEBOOK *";       ///< the notebook has a line not yet looked at
inline constexpr const char* kNotebookHead = "NOTEBOOK   J CLOSE";   ///< the head of the open notebook

// the map (render/MapView.h)
inline constexpr const char* kSheetPast = "A  PAST";
inline constexpr const char* kSheetNow = "B  NOW";
inline constexpr const char* kOptMap = "MAP";
inline constexpr const char* kOptDifference = "DIFFERENCE";
inline constexpr const char* kOptZoomIn = "ZOOM +";
inline constexpr const char* kOptZoomOut = "ZOOM -";
inline constexpr const char* kOptCenter = "CENTER";
inline constexpr const char* kOptMark = "MARK";
inline constexpr const char* kHintTurn = "TURN SHEET";
inline constexpr const char* kHintType = "TYPE";
inline constexpr const char* kHintZoom = "ZOOM";
inline constexpr const char* kHintClose = "CLOSE";

/// Every word of this file (tests/test_text.cpp).
inline constexpr const char* kAll[] = {kLanternBehind, kPutItDown, kInTheAir,      kNoPlace,   kHandsFull,  kHolding,
                                       kNotebookUnread, kNotebookHead, kSheetPast, kSheetNow,  kOptMap,     kOptDifference,
                                       kOptZoomIn,      kOptZoomOut,   kOptCenter, kOptMark,   kHintTurn,   kHintType,
                                       kHintZoom,       kHintClose};

} // namespace dl::words
