// Book.h - Nagi's notebook as the game holds it (docs/DESIGN.md 4): open or shut, the page and the photo turned over, and
// the icon in the corner when a line is added. What a page says is scene/NotebookPages.h, where it stands on the screen
// render/NotebookPage.h; this joins the two with the keys and the pointer, so the session only passes them on.
// Pointer: a tab turns to its page, a photo of the album turns over to its back and again to its picture.
// Turning: a step goes through the sheets of a page and on to the next page (notepage::Turn). The layout is worked out
//          at each call for the window of now (SetWindow, once a frame): it may change while the book is open.
// Opening: the dark comes and the page rises the last bit to its place in kOpenSeconds; only as the book opens, a turned page is
//          there at once. The map only gets the dark: its ink is the caller's and would stay behind.
// Seen:    the facts of the open sheet lose their pencil dot the next time the page is shown.
// Icon:    a line added to the page of facts, a photo that shows something else now, or help grown exact (10.9): the pencil writes on a slip
//          in the corner with the key of the notebook, and the notebook then opens at that page. The line itself is not on it. It waits while the
//          book is open and while somebody speaks. What she is about, once it is another, has a slip of its own: one line in large letters over a
//          stroke, as the first line of the list.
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
#include <map>
#include <string>
#include <vector>

namespace dl::notepage
{

inline constexpr float kIconSeconds = 3.0f; ///< UNITS: seconds the slip of a new line stays (DESIGN 4). TUNE: 2 .. 4
inline constexpr float kHelpSeconds = 10.0f; ///< UNITS: seconds the slip stays when help has grown exact (10.9): the player is stuck. TUNE: 6 .. 12
inline constexpr float kGather = 60.0f;     ///< UNITS: seconds after a slip in which further clues have none while the notebook is unread. TUNE: 40 .. 90
inline constexpr float kIconFade = 0.4f;    ///< UNITS: seconds it takes to come and to go, inside kIconSeconds
inline constexpr float kOpenSeconds = 0.2f; ///< UNITS: seconds the book takes to open. TUNE: 0.15 .. 0.35
inline constexpr float kOpenRise = 0.04f;   ///< how far below its place it begins, of the window's height. TUNE
inline constexpr float kBookDim = 0.55f;    ///< the alpha of the dark over the view behind the book. TUNE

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
        if (!tsv::ReadFile("data/questions.tsv", questions, error) || !m_pages.ParseQuestions(questions, error))
        {
            return false;
        }
        std::string changed;
        if (!tsv::ReadFile("data/changed.tsv", changed, error) || !m_pages.ParseChanges(changed, error))
        {
            return false;
        }
        std::map<std::string, std::string> threads;
        for (const help::Clue& c : m_clues.Rows())
        {
            threads[c.fact] = c.thread;
        }
        m_pages.AddThreads(std::move(threads));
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

    /// Opens at the page of what is new and was not looked at, else at the page last read.
    void Open(const day::Day& day)
    {
        Show(m_unread ? m_newsPage : m_pages.Last(), 0, day);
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
        m_sinceSlip += m_newsWaits ? 0.0f : dt;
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
        if (back && m_pages.ChangedNow(day))
        {
            Tell(pages::Page::Album, false);
        }
        const std::vector<pages::FactLine> added = m_pages.Added(day);
        // WHY not for a question alone: it thinks in the player's place; the page has it
        const bool learned = std::any_of(added.begin(), added.end(), [](const pages::FactLine& f) { return f.fact.rfind(pages::kAsks, 0) != 0; });
        if (learned)
        {
            Tell(pages::Page::Knows, false);
        }
        if (help::IconNow(m_hint, now))
        {
            Tell(pages::Page::Knows, true);
            m_newsLasts = kHelpSeconds;
        }
        m_hint = now;
        if (!m_aimKnown)
        {
            m_aimTold = m_aim;
            m_aimKnown = !m_aim.empty();
        }
        else if (searching && back && !m_aim.empty() && m_aim != m_aimTold) // in the noon it would tell that something has worked
        {
            m_aimTold = m_aim;
            Tell(pages::Page::List, true);
        }
        PassNews(dt, quiet && m_saved.empty());
    }

    /// A game goes on from a save: what it holds is not new, but for the flags `unseen`, left before she saw the night.
    void Settle(const day::Day& day, const std::set<std::string>& unseen = {})
    {
        m_pages.Settle(day, unseen);
        m_stuck = help::Stuck{};
        m_hint = m_clues.For(day, 0.0f, m_help);
        m_saved.clear();
        m_newsWaits = false;
        m_unread = false;
        m_newsFor = 0.0f;
        m_newsSeen = 0.0f;
        m_newsLasts = kIconSeconds;
        m_sinceSlip = kGather;
        m_aimKnown = false;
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

    /// The slip of a new line is in the corner.
    bool News() const
    {
        return m_newsWaits && m_newsSeen > 0.0f;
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
        if (News())
        {
            DrawSlip(batch);
        }
    }

  private:
    static constexpr int kScrawls = 2;  // rows on the slip
    static constexpr int kStrokes = 22; // of the pencil in a row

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

    /// The slip in the corner: rows that the pencil is writing, the red dot of what is new, and the key. WHY not the line: read out as she came
    /// up to a thing it told what the thing means before the player had looked, and after a talk it was the same words again.
    void DrawSlip(OverlayBatch& batch) const
    {
        const float alpha = std::min(m_newsSeen, std::clamp(std::min(m_newsFor, m_newsLasts - m_newsFor) / kIconFade, 0.0f, 1.0f));
        const float scale = subtitle::ScaleFor(LinePixel(m_height, false)); // as large as what is said
        const prompttag::Key key{"Q", "NOTEBOOK"};
        const float text = OverlayBatch::TextHeight(scale);
        const float hair = std::max(1.0f, std::round(m_height / 360.0f));
        const float edge = std::round(1.6f * text); // left of the rows: the binding and the dot
        const float w = edge + std::round(prompttag::KeyWidth(key, scale) + 0.6f * text);
        const float h = std::round(3.3f * text);
        const float x = m_width - w - std::round(0.7f * text);
        const float y = std::round(0.7f * text);
        OverlayColor paper = Paper(1.0f);
        paper.a = alpha;
        ink::AddSheet(batch, x, y, w, h, 2.0f * hair, paper);
        batch.AddRect(x, y, std::round(0.3f * text), h, {0.45f, 0.25f, 0.20f, alpha}); // the red edge of the notebook it is a page of
        const float left = x + edge;
        const float whole = x + w - std::round(0.5f * text) - left;
        const bool aim = m_newsPage == pages::Page::List;
        const int rows = aim ? 1 : kScrawls;
        const float tall = aim ? 1.8f : 1.0f; // the letters of the first line of the list are larger
        const float written = std::clamp(m_newsFor / (0.6f * kIconSeconds), 0.0f, 1.0f) * static_cast<float>(rows);
        if (aim && written >= 1.0f)
        {
            batch.AddRect(left, y + std::round(1.5f * text), whole, 2.0f * hair, Pencil(0.8f * alpha));
        }
        for (int row = 0; row < rows; ++row)
        {
            const float base = y + std::round((0.75f + 0.62f * static_cast<float>(row)) * text) + (aim ? std::round(0.2f * text) : 0.0f);
            if (!aim)
            {
                batch.AddRect(left, base + std::round(0.22f * text), whole, 1.0f, ink::Rule(0.55f * alpha));
            }
            const float length = whole * (row + 1 == kScrawls ? 0.6f : 0.95f);
            const int steps = static_cast<int>(std::clamp(written - static_cast<float>(row), 0.0f, 1.0f) * static_cast<float>(kStrokes));
            const auto point = [&](int k, float& px, float& py)
            {
                const float t = static_cast<float>(k);
                px = left + length * t / static_cast<float>(kStrokes);
                py = base + 0.16f * tall * text * std::sin(2.1f * t + static_cast<float>(row)) * (0.6f + 0.4f * std::sin(0.9f * t)); // a hand, too small to read
            };
            for (int k = 0; k < steps; ++k)
            {
                float x0 = 0.0f, y0 = 0.0f, x1 = 0.0f, y1 = 0.0f;
                point(k, x0, y0);
                point(k + 1, x1, y1);
                batch.AddLine(x0, y0, x1, y1, aim ? 1.6f * hair : hair, Pencil(0.85f * alpha));
            }
        }
        const float dot = std::round(0.3f * text);
        batch.AddRect(x + std::round(0.85f * text), y + std::round(0.6f * text), dot, dot, ink::Red(alpha));
        prompttag::AddKey(batch, left, y + h - std::round(1.35f * text), scale, key, alpha);
    }

    /// Something new stands on `page`. Another aim is not covered by a clue that comes with it. Not `always`: no slip soon after another one
    /// that nobody has looked up. WHY: by the stair five came in 40 s, and a reader of a played run no longer heeded any.
    void Tell(pages::Page page, bool always)
    {
        const bool withAim = m_newsWaits && m_newsPage == pages::Page::List;
        m_newsWaits = m_newsWaits || always || !m_unread || m_sinceSlip >= kGather;
        m_newsPage = withAim ? m_newsPage : page;
        m_unread = true;
    }

    /// The slip, one frame on: all that is new at once has one. A line that begins over it sends it away; after the line it comes again from
    /// its start, unless most of its time was over: then it was seen.
    void PassNews(float dt, bool quiet)
    {
        if (!m_newsWaits)
        {
            return;
        }
        m_newsSeen = std::clamp(m_newsSeen + (quiet ? dt : -dt) / kIconFade, 0.0f, 1.0f);
        m_newsFor += quiet ? dt : 0.0f;
        const bool sentAway = !quiet && m_newsSeen <= 0.0f && m_newsFor > 0.0f;
        m_newsWaits = m_newsFor < (sentAway ? 0.5f : 1.0f) * m_newsLasts;
        if (!m_newsWaits || sentAway)
        {
            m_newsFor = 0.0f;
        }
        m_newsSeen = m_newsWaits ? m_newsSeen : 0.0f;
        if (!m_newsWaits)
        {
            m_newsLasts = kIconSeconds;
            // WHY another aim begins anew: the clues before it were of something else, and what Aji then says of Suzu tells where to go
            m_sinceSlip = m_newsPage == pages::Page::List ? kGather : 0.0f;
        }
    }

    std::string LineOver() const
    {
        const pages::Page page = m_pages.Current().page;
        return page == pages::Page::List ? m_aim : page == pages::Page::Knows && m_hint.any ? m_hint.line : std::string();
    }

    std::string m_aim;
    std::string m_aimTold;   ///< the one that the player had a slip of, or read
    bool m_aimKnown = false; ///< false after a load: the first aim is then not new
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
    bool m_newsWaits = false; ///< the slip is to be shown, or shows
    bool m_unread = false;    ///< something is new since the book was last open
    pages::Page m_newsPage = pages::Page::Knows; ///< where the newest of it stands
    float m_newsFor = 0.0f; ///< UNITS: seconds the slip has shown
    float m_newsLasts = kIconSeconds; ///< UNITS: seconds it stays
    float m_sinceSlip = kGather;      ///< UNITS: seconds since the last one was gone
    float m_newsSeen = 0.0f; ///< 0 .. 1: 0 while it waits for somebody's words (PassNews)

    static bool Inside(const Box& b, float x, float y)
    {
        return x >= b.x && x < b.Right() && y >= b.y && y < b.Bottom();
    }

    void Show(pages::Page page, int sheet, const day::Day& day)
    {
        m_pages.Show(page, day, sheet);
        if (page == m_newsPage)
        {
            m_unread = false;
            m_newsWaits = false;
            m_newsLasts = kIconSeconds;
        }
        m_aimTold = page == pages::Page::List ? m_aim : m_aimTold;
        m_openFor = m_open ? m_openFor : 0.0f; // a turned page does not rise again
        m_open = true;
        m_turned = -1;
        m_shownFor = 0.0f;
        m_pages.Seen(OnSheet(Place(), m_pages.Current()));
    }
};

} // namespace dl::notepage
