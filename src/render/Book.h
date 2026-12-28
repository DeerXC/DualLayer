// Book.h - Nagi's notebook as the game holds it (docs/DESIGN.md 4): open or shut, the page and the photo turned over, and
// the icon in the corner when a line is added. What a page says is scene/NotebookPages.h, where it stands on the screen
// render/NotebookPage.h; this joins the two with the keys and the pointer, so the session only passes them on.
// Pointer: a tab turns to its page, a photo of the album turns over to its back and again to its picture.
// Turning: a step goes through the sheets of a page and on to the next page (notepage::Turn). The layout is worked out
//          at each call for the window of now (SetWindow, once a frame): it may change while the book is open.
// Opening: the dark comes and the page rises the last bit to its place in kOpenSeconds; only as the book opens, a turned page is
//          there at once. The map only gets the dark: its ink is the caller's and would stay behind.
// Seen:    the facts of the open sheet lose their pencil dot the next time the page is shown.
// Icon:    a line added to the page of facts, or help grown exact (10.9), shows in the corner with the line, for as long as
//          it takes to read (IconSeconds). Lines that come together are shown one after the other. It waits while the book is open:
//          the line is then on the page itself; and while somebody speaks, for two texts at once are neither of them read.
// Plain C++, no Windows: tested without a window (tests/test_book.cpp).
#pragma once

#include "render/NotebookPage.h"
#include "render/PhotoFan.h"
#include "render/PromptTag.h"
#include "render/SavedNames.h"
#include "scene/Day.h"
#include "scene/Help.h"
#include "scene/NotebookPages.h"
#include "scene/PhotoSpots.h"
#include "scene/Talk.h"

#include <algorithm>
#include <cmath>
#include <deque>
#include <map>
#include <string>
#include <vector>

namespace dl::notepage
{

inline constexpr float kIconSeconds = 3.0f; ///< UNITS: seconds the icon of a new line stays at least (DESIGN 4)
inline constexpr float kIconFade = 0.4f;    ///< UNITS: seconds it takes to come and to go, inside kIconSeconds
inline constexpr std::size_t kIconCells = 28; ///< the width of the line beside it; a longer one goes on in the next row

inline constexpr float kOpenSeconds = 0.2f; ///< UNITS: seconds the book takes to open. TUNE: 0.15 .. 0.35
inline constexpr float kOpenRise = 0.04f;   ///< how far below its place it begins, of the window's height. TUNE
inline constexpr float kBookDim = 0.55f;    ///< the alpha of the dark over the view behind the book. TUNE

/// How long the icon stays with `line`, UNITS: seconds.
inline float IconSeconds(const std::string& line)
{
    return std::max(kIconSeconds, text::ReadSeconds(line));
}

class Book
{
  public:
    /// The tables of the pages (data/lost.tsv, facts.tsv, help.tsv and the people a name is checked against), the backs of
    /// `spots` and the pictures of those that have a place (app/TownSessionPhotos.cpp). False with `error` on a fault: the book is then empty.
    bool Load(const photo::PhotoSpots& spots, std::string& error)
    {
        talk::Talks people;
        if (!people.Load("data/people.tsv", "data/talk.tsv", error) ||
            !m_pages.Load("data/lost.tsv", "data/facts.tsv", people, error) || !m_clues.Load("data/help.tsv", error))
        {
            return false;
        }
        std::string questions;
        std::map<std::string, std::string> threads;
        for (const help::Clue& c : m_clues.Rows())
        {
            threads[c.fact] = c.thread;
        }
        m_pages.AddThreads(std::move(threads));
        if (!tsv::ReadFile("data/questions.tsv", questions, error) || !m_pages.ParseQuestions(questions, error))
        {
            return false;
        }
        std::string changed;
        if (!tsv::ReadFile("data/changed.tsv", changed, error) || !m_pages.ParseChanges(changed, error))
        {
            return false;
        }
        m_pages.SetBacks(spots.Backs());
        m_pages.SetPlaces(spots.Places());
        std::map<std::string, std::string> pictures;
        for (const photo::Spot& spot : spots.All())
        {
            if (spot.placed)
            {
                pictures[spot.id] = photo::PictureName(spot.id);
            }
        }
        m_pages.SetPictures(pictures);
        return true;
    }

    /// The photos of the album, in their order (the hand in a talk: render/PhotoFan.h).
    std::vector<pages::AlbumPhoto> Photos(const day::Day& day) const
    {
        return m_pages.Album(day);
    }

    /// Where and when the photo was taken.
    std::string PhotoCaption(const std::string& id) const
    {
        return m_pages.Caption(id);
    }

    /// Names of the saved are on the screen, or wait for a quiet moment to be ringed.
    bool TellsNames() const
    {
        return !m_saved.empty();
    }

    /// The open threads that the player follows (help::Clues::Followed).
    std::vector<std::string> Followed(const day::Day& day) const
    {
        return m_clues.Followed(day);
    }

    void SetSettings(const NotebookSettings& page, const help::HelpSettings& help)
    {
        m_settings = page;
        m_help = help;
    }

    /// The list as it was read (scene/Homes.h takes the flag of each household from it).
    const std::vector<pages::Lost>& LostRows() const
    {
        return m_pages.LostRows();
    }

    /// UNITS: pixels: the window the book is laid out in.
    void SetWindow(float width, float height)
    {
        m_width = width;
        m_height = height;
    }

    pages::Pages& Pages()
    {
        return m_pages;
    }

    bool IsOpen() const
    {
        return m_open;
    }
    bool OnMap() const
    {
        return m_open && m_pages.Current().page == pages::Page::Map;
    }
    /// The photo of the album shown by its back, -1: none.
    int Turned() const
    {
        return m_turned;
    }

    /// Opens at the page last read.
    void Open(const day::Day& day)
    {
        Show(m_pages.Last(), 0, day);
    }
    /// Opens at `page`, or turns to it.
    void OpenAt(pages::Page page, const day::Day& day)
    {
        Show(page, 0, day);
    }
    void Close()
    {
        m_open = false;
    }

    /// Turns on (+1) or back (-1).
    void Turn(int step, const day::Day& day)
    {
        const notepage::Turned to = notepage::Turn(m_pages.Current(), Place(), step);
        if (m_open && (to.page != m_pages.Current().page || to.sheet != m_pages.Current().sheet))
        {
            Show(to.page, to.sheet, day);
        }
    }

    /// Without a pointer: the next photo of the album by its back, after the last none.
    void TurnNext()
    {
        const int count = static_cast<int>(m_pages.Current().album.size());
        m_turned = m_turned + 1 < count ? m_turned + 1 : -1;
    }

    /// The pointer pressed at (x, y). True when it hit a tab or a photo.
    bool Click(float x, float y, const day::Day& day)
    {
        if (!m_open)
        {
            return false;
        }
        const Layout layout = Place();
        for (int p = 0; p < pages::kPageCount; ++p)
        {
            if (Inside(layout.tabs[p], x, y))
            {
                Show(static_cast<pages::Page>(p), 0, day);
                return true;
            }
        }
        for (std::size_t i = 0; i < layout.cards.size(); ++i)
        {
            if (Inside(layout.cards[i].card, x, y))
            {
                m_turned = m_turned == static_cast<int>(i) ? -1 : static_cast<int>(i);
                return true;
            }
        }
        return false;
    }

    /// Once a frame. `dt`: the seconds of the frame, also while the book is open (a saved name fades then).
    /// `searching`: she looks for the clues by now, so time without one counts toward help (10.9); before, there is nothing to be stuck at.
    /// `back`: she stands in the night a return has changed: only there the names of the saved are news.
    /// `quiet`: nobody speaks and nothing is read: two texts at once are neither of them read, so the corner waits.
    void Update(float dt, const day::Day& day, bool searching = true, bool back = true, bool quiet = true)
    {
        if (m_open)
        {
            m_shownFor += dt;
            m_openFor += dt;
            return;
        }
        m_stuck.Update(searching ? dt : 0.0f, day);
        const help::Hint now = m_clues.For(day, m_stuck.Seconds(), m_help);
        const std::vector<std::string> saved = back ? m_pages.SavedNow(day) : std::vector<std::string>{};
        if (!saved.empty())
        {
            m_saved.insert(m_saved.end(), saved.begin(), saved.end()); // two changes before one return: one strip
            m_savedFor = 0.0f;
        }
        if (!m_saved.empty() && quiet)
        {
            m_savedFor += dt;
            if (m_savedFor >= savednames::Seconds(m_saved.size()))
            {
                m_saved.clear();
                m_pages.RingedSeen(day); // the pencil does not go round them again as the list is opened
            }
        }
        for (const std::string& line : back ? m_pages.ChangedNow(day) : std::vector<std::string>{})
        {
            m_news.push_back({line, {}});
        }
        for (const pages::FactLine& f : m_pages.Added(day))
        {
            if (f.fact.rfind(pages::kAsks, 0) != 0) // WHY not the questions: read out unasked, they think in the player's place; the page has them
            {
                m_news.push_back({f.text, ThreadOf(f.fact)});
            }
        }
        if (help::IconNow(m_hint, now))
        {
            m_news.push_back({now.line, {}});
        }
        m_hint = now;
        // a slip that still waits as its thread is done would send her back to what she has just mended; the page has the line
        const auto shown = m_news.begin() + (m_newsSeen > 0.0f && !m_news.empty() ? 1 : 0);
        m_news.erase(std::remove_if(shown, m_news.end(), [&](const Slip& s) { return !s.thread.empty() && day.Has(s.thread); }), m_news.end());
        PassNews(dt, quiet && m_saved.empty());
    }

    /// A game goes on from a save: what it holds is not new, but for the flags `unseen`, left before she saw the night.
    void Settle(const day::Day& day, const std::set<std::string>& unseen = {})
    {
        m_pages.Settle(day, unseen);
        m_stuck = help::Stuck{};
        m_hint = m_clues.For(day, 0.0f, m_help);
        m_saved.clear();
        m_news.clear();
        m_newsFor = 0.0f;
        m_newsSeen = 0.0f;
    }

    /// How many of the saved names the pencil has begun to cross off; 0 while there are none.
    int Strokes() const
    {
        return m_saved.empty() ? 0 : savednames::Begun(m_saved.size(), m_savedFor);
    }

    /// What help says now (the map draws its circle).
    const help::Hint& Help() const
    {
        return m_hint;
    }

    /// The line beside the icon; "" while there is none, or while it waits.
    std::string_view News() const
    {
        return m_news.empty() || m_newsSeen <= 0.0f ? std::string_view() : std::string_view(m_news.front().line);
    }

    Layout Place() const
    {
        return Arrange(m_width, m_height, m_settings, m_pages.Current(), LineOver());
    }

    /// What she is about (scene/Aims.h): the first line of the list.
    void SetAim(const std::string& line)
    {
        m_aim = line;
    }

    /// The page of the list as a picture, for the last photo to lie on (DESIGN 5.4): the book stays shut, so the game goes on and no key turns it.
    void TakeOutList(const day::Day& day)
    {
        m_pages.Show(pages::Page::List, day, 0);
    }
    /// `up`: 0 under the edge of the screen, 1 in its place. TakeOutList first. Returns the part of it without a name, for the photo.
    Box DrawList(OverlayBatch& batch, float up, float seconds) const
    {
        Layout page = Lowered(Place(), std::round((1.0f - up) * m_height));
        for (Box& tab : page.tabs)
        {
            tab.y = 2.0f * m_height; // out of the picture: nothing is turned to here
        }
        batch.AddRect(0.0f, 0.0f, m_width, m_height, {0.0f, 0.0f, 0.0f, kBookDim * up});
        notepage::Draw(batch, page, m_pages.Current(), seconds, m_settings, -1);
        return notepage::BareCorner(page);
    }

    /// UNITS: pixels, whole: how far below its place the page is drawn while the book opens; 0 from kOpenSeconds on, and on the map.
    float Rise() const
    {
        return OnMap() ? 0.0f : std::round((1.0f - photofan::Ease(m_openFor / kOpenSeconds)) * kOpenRise * m_height);
    }

    /// The open book over a dimmed view, or the icon of a new line. The map's ink is the caller's (render/MapView.h), on
    /// Place().content.
    void Draw(OverlayBatch& batch) const
    {
        if (m_open)
        {
            batch.AddRect(0.0f, 0.0f, m_width, m_height, {0.0f, 0.0f, 0.0f, kBookDim * photofan::Ease(m_openFor / kOpenSeconds)});
            const notepage::Layout layout = Place();
            const float rise = Rise();
            notepage::Draw(batch, Lowered(layout, rise), m_pages.Current(), m_shownFor, m_settings, m_turned);
            DrawKeys(batch);
            return;
        }
        if (m_savedFor > 0.0f)
        {
            savednames::Draw(batch, m_width, m_height, m_saved, m_savedFor);
        }
        if (News().empty())
        {
            return;
        }
        const float alpha =
            std::min(m_newsSeen, std::clamp(std::min(m_newsFor, SlipSeconds() - m_newsFor) / kIconFade, 0.0f, 1.0f));
        const float scale = subtitle::ScaleFor(LinePixel(m_height, false)); // as large as what is said
        const std::vector<std::string> rows = WrapText(m_news.front().line, kIconCells);
        const float text = OverlayBatch::TextHeight(scale);
        const float row = std::round(1.3f * text);
        float wide = 0.0f;
        for (const std::string& line : rows)
        {
            wide = std::max(wide, OverlayBatch::TextWidth(line.c_str(), scale));
        }
        const float tall = text + row * static_cast<float>(std::max<std::size_t>(rows.size(), 1) - 1);
        const float spine = std::round(0.35f * text); // the red edge of the notebook the slip is a page of
        const float pad = std::round(0.7f * text);
        const float w = spine + wide + 2.0f * pad;
        const float h = tall + 1.6f * pad;
        const float x = m_width - w - pad;
        const float y = pad;
        const float shade = std::round(0.12f * text);
        batch.AddRect(x + shade, y + shade, w, h, {0.0f, 0.0f, 0.0f, 0.35f * alpha});
        OverlayColor paper = Paper(1.0f);
        paper.a = 0.96f * alpha;
        batch.AddRect(x, y, w, h, paper);
        batch.AddRect(x, y, spine, h, {0.45f, 0.25f, 0.20f, alpha});
        for (std::size_t i = 0; i < rows.size(); ++i)
        {
            const float at = y + std::round((h - tall) * 0.5f) + row * static_cast<float>(i);
            batch.AddText(x + spine + pad, at, scale, rows[i].c_str(), Pencil(0.95f * alpha));
        }
    }

  private:
    /// The keys of the open page, on a strip under the paper: at the church's board the notebook opens by itself, before any key of it was told.
    void DrawKeys(OverlayBatch& batch) const
    {
        const int width = static_cast<int>(m_width);
        const int height = static_cast<int>(m_height);
        const prompttag::Key turn{"A D", "TURN THE PAGE"};
        const prompttag::Key close{"Q", "CLOSE"};
        switch (m_pages.Current().page)
        {
        case pages::Page::Album:
            prompttag::AddStrip(batch, width, height, {turn, {"CLICK", "SEE THE BACK"}, close}, "", 1.0f, false);
            break;
        case pages::Page::Map:
            prompttag::AddStrip(batch, width, height, {turn, {"ARROWS", "MOVE"}, {"E", words::kOptMark}, close}, "", 1.0f, false);
            break;
        default:
            prompttag::AddStrip(batch, width, height, {turn, close}, "", 1.0f, false);
            break;
        }
    }

    /// The slip in the corner, one frame on. A line that begins over it sends it away; after the line it comes again from its start, unless
    /// most of its time was over: then it was read.
    void PassNews(float dt, bool quiet)
    {
        if (m_news.empty())
        {
            return;
        }
        m_newsSeen = std::clamp(m_newsSeen + (quiet ? dt : -dt) / kIconFade, 0.0f, 1.0f);
        m_newsFor += quiet ? dt : 0.0f;
        const bool sentAway = !quiet && m_newsSeen <= 0.0f && m_newsFor > 0.0f;
        const bool read = m_newsFor >= (sentAway ? 0.5f : 1.0f) * SlipSeconds();
        if (read)
        {
            m_news.pop_front();
        }
        if (read || sentAway)
        {
            m_newsFor = 0.0f;
        }
        if (m_news.empty())
        {
            m_newsSeen = 0.0f;
        }
    }

    /// A line beside the icon, and the flag that marks its thread done; "" for a line of none.
    struct Slip
    {
        std::string line;
        std::string thread;
    };

    std::string ThreadOf(const std::string& fact) const
    {
        for (const help::Clue& c : m_clues.Rows())
        {
            if (c.fact == fact)
            {
                return c.thread;
            }
        }
        return {};
    }

    float SlipSeconds() const
    {
        return IconSeconds(m_news.front().line);
    }

    std::string LineOver() const
    {
        const pages::Page page = m_pages.Current().page;
        return page == pages::Page::List ? m_aim : page == pages::Page::Knows && m_hint.any ? m_hint.line : std::string();
    }

    std::string m_aim;
    pages::Pages m_pages;
    help::Clues m_clues;
    help::Stuck m_stuck;
    help::Hint m_hint;
    NotebookSettings m_settings;
    help::HelpSettings m_help;
    float m_width = 0.0f;
    float m_height = 0.0f;
    bool m_open = false;
    int m_turned = -1;
    float m_shownFor = 0.0f; ///< UNITS: seconds since the page was shown
    float m_openFor = 0.0f;  ///< UNITS: seconds since the book was opened
    std::vector<std::string> m_saved; ///< the names that the pencil goes through now (render/SavedNames.h)
    float m_savedFor = 0.0f; ///< UNITS: seconds they have been on the screen
    std::deque<Slip> m_news;
    float m_newsFor = 0.0f; ///< UNITS: seconds the first of m_news has shown
    float m_newsSeen = 0.0f; ///< 0 .. 1: 0 while it waits for somebody's words (PassNews)

    static bool Inside(const Box& b, float x, float y)
    {
        return x >= b.x && x < b.Right() && y >= b.y && y < b.Bottom();
    }

    void Show(pages::Page page, int sheet, const day::Day& day)
    {
        m_pages.Show(page, day, sheet);
        m_openFor = m_open ? m_openFor : 0.0f; // a turned page does not rise again
        m_open = true;
        m_turned = -1;
        m_shownFor = 0.0f;
        m_pages.Seen(OnSheet(Place(), m_pages.Current()));
    }
};

} // namespace dl::notepage
