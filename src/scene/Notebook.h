// Notebook.h - the notebook of the traveller (docs/DESIGN.md 4): what has been found, as short lines, under the
// question each belongs to. It writes itself; there is no counter, no list of tasks, no score.
// Pages:     one for each question of the island (docs/DESIGN.md 8), opened when its picture has been seen (the dark
//            lighthouse and the wreck of the Alba are in the first frame). A page has its title and a first line that
//            is the picture itself; the lines found by reading marks follow, in the order they were found, once each.
//            A mark's text goes to the page named by the `item` of its Read thing in the town file ("Q1" .. "Q4").
// Unread:    a page with a line that has not been looked at carries a mark (the notebook says "more to find here" only
//            by that mark, never as an answer or an instruction).
// Font:      the overlay font has capitals only (scene/Prompts.h), so the lines are capitals; the Japanese of the
//            design needs a font of its own (CHANGELOG, KI-40).
// Plain data, no Windows, no Direct3D: tested without a window (tests/test_notebook.cpp).
#pragma once

#include <cstddef>
#include <string>
#include <vector>

namespace dl::town
{

struct NotePage
{
    const char* id;    ///< "Q1" .. "Q4"
    const char* title; ///< the question
    const char* first; ///< the picture, as the first line
};

/// The pages of the notebook, in the order of the questions.
inline constexpr NotePage kNotePages[] = {
    {"Q1", "WHY DID THE ALBA SINK?", "THE MAST OF THE ALBA STANDS OUTSIDE THE SEA GATE."},
    {"Q2", "WHY COULD NOBODY GET UP?", "THE STALL STAIR IS BURIED UNDER ITS LINTEL."},
    {"Q3", "WHY WAS THE BELL SILENT?", "THE BELL HANGS IN ITS TOWER WITH NO ROPE."},
    {"Q4", "WHY WAS THE LIGHTHOUSE DARK?", "THE LIGHTHOUSE IS DARK."},
};

inline constexpr std::size_t kNotePageCount = sizeof(kNotePages) / sizeof(kNotePages[0]);

class Notebook
{
  public:
    /// The index of the page `id`, or -1.
    static int PageOf(const std::string& id)
    {
        for (std::size_t i = 0; i < kNotePageCount; ++i)
        {
            if (id == kNotePages[i].id)
            {
                return static_cast<int>(i);
            }
        }
        return -1;
    }

    /// Opens a page (its picture has been seen). True when it was not open.
    bool Open(const std::string& id)
    {
        const int p = PageOf(id);
        if (p < 0 || m_open[static_cast<std::size_t>(p)])
        {
            return false;
        }
        m_open[static_cast<std::size_t>(p)] = true;
        m_unread[static_cast<std::size_t>(p)] = true;
        return true;
    }

    /// Writes a line under a page (opening it if it is not open). False when there is no such page, the line is empty
    /// or it is already written.
    bool Add(const std::string& id, const std::string& line)
    {
        const int p = PageOf(id);
        if (p < 0 || line.empty())
        {
            return false;
        }
        const std::size_t k = static_cast<std::size_t>(p);
        for (const std::string& have : m_lines[k])
        {
            if (have == line)
            {
                return false;
            }
        }
        Open(id);
        m_lines[k].push_back(line);
        m_unread[k] = true;
        return true;
    }

    bool IsOpen(std::size_t page) const
    {
        return page < kNotePageCount && m_open[page];
    }
    const std::vector<std::string>& Lines(std::size_t page) const
    {
        static const std::vector<std::string> none;
        return page < kNotePageCount ? m_lines[page] : none;
    }
    int OpenPages() const
    {
        int n = 0;
        for (const bool o : m_open)
        {
            n += o ? 1 : 0;
        }
        return n;
    }
    /// True when a page has a line that has not been looked at.
    bool Unread(std::size_t page) const
    {
        return page < kNotePageCount && m_unread[page];
    }
    bool AnyUnread() const
    {
        for (const bool u : m_unread)
        {
            if (u)
            {
                return true;
            }
        }
        return false;
    }
    /// The notebook has been looked at: nothing is unread.
    void MarkRead()
    {
        for (bool& u : m_unread)
        {
            u = false;
        }
    }
    void Clear()
    {
        *this = Notebook{};
    }

  private:
    bool m_open[kNotePageCount] = {};
    bool m_unread[kNotePageCount] = {};
    std::vector<std::string> m_lines[kNotePageCount];
};

} // namespace dl::town
