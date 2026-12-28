// BeatPlay.h - a sequence of beats as the picture shows it (docs/DESIGN.md 5, 12.1): the steps that scene/Beats.h gives
// back are done here as far as they are a state of the screen (black, the card, the line, the prompt, the player
// stopped); the things and the shots are given to the game, which has them (app/TownSessionBeats.cpp).
// Black:  0 the picture, 1 black. A fade runs from where the black stands to its end in its own seconds; a card on it, and a
//         caption over the picture, stay until the next fade begins.
// Line:   shown for as long as it takes to read (LineSeconds), or until the next one; the last fade of it takes kLineFade.
// Prompt: shown until its key is pressed. Of a place: a prompt whose step waited for a place belongs to it, so it is
//         shown, and its key counts, only while the player stands there.
// Plain C++, no Windows: tested without a window (tests/test_beatplay.cpp).
#pragma once

#include "core/Text.h"
#include "scene/Beats.h"

#include <algorithm>
#include <set>
#include <string>
#include <vector>

namespace dl::beats
{

/// The scene `<flag>_saved` of the first flag in `now` that `seen` does not have, null for none. `seen` takes in the flags up to that one, so
/// a second change made before the same return gets its scene at the next call; a flag taken back leaves it.
inline const Sequence* NextSaved(const Beats& all, const std::set<std::string>& now, std::set<std::string>& seen)
{
    std::erase_if(seen, [&](const std::string& flag) { return now.count(flag) == 0; });
    for (const std::string& flag : now)
    {
        if (seen.insert(flag).second)
        {
            if (const Sequence* saved = all.Find(flag + "_saved"))
            {
                return saved;
            }
        }
    }
    return nullptr;
}

class BeatPlay
{
  public:
    static constexpr float kLineSeconds = 4.0f; // TUNE: 3 .. 6: the least, for a short line
    static constexpr float kLineFade = 0.4f;

    /// How long `line` (UTF-8) stays, UNITS: seconds.
    static float LineSeconds(const std::string& line)
    {
        return std::max(kLineSeconds, text::ReadSeconds(line));
    }

    /// Plays the part of `sequence` from the step `from` (BeatRun::Start), which must outlive the play. The player walks until a step stops them.
    void Start(const Sequence& sequence, std::size_t from = 0)
    {
        *this = BeatPlay{};
        m_run.Start(sequence, from);
    }

    /// Whether this is a part that waited until its shot was in sight.
    bool Shown() const
    {
        return m_run.Shown();
    }

    bool Playing() const
    {
        return m_run.Playing();
    }

    /// UNITS: seconds until the last word of the part is read: as long as what it speaks of stays in the picture.
    float SecondsLeft() const
    {
        float waits = 0.0f;
        float read = m_lineLeft;
        for (const Step* s : m_run.Left())
        {
            waits += s->seconds;
            read = s->act == Act::Line ? waits + LineSeconds(s->line) : read;
        }
        return std::max(waits, read);
    }

    /// Whether the camera has to stay down while this plays: a scene to be looked at, that asks for no photo itself. Words alone are
    /// heard with the camera up as well: told to raise it, nobody waits for the end of a sentence.
    bool HoldsCamera() const
    {
        return m_run.Playing() && !m_run.WaitsForCamera() && !m_run.OnlyWordsLeft();
    }

    /// The player has read the line: it goes, and the next one comes at once. Nothing happens in its first moment, so that a press
    /// meant for the thing before does not take it away unseen. Returns whether the press was used.
    bool Hurry()
    {
        constexpr float kUnread = 0.35f; // UNITS: seconds. TUNE: 0.25 .. 0.6
        if (Line() == nullptr || !Prompt().empty() || LineSeconds(m_line->line) - m_lineLeft < kUnread)
        {
            return false;
        }
        m_lineLeft = 0.0f;
        m_run.Hurry();
        return true;
    }

    /// One frame: the places the player stands in and the keys pressed. The steps for the game (things, shots, sounds)
    /// are added to `out` in order.
    void Update(float dt, const std::vector<std::string>& places, const std::vector<std::string>& keys,
                std::vector<const Step*>& out)
    {
        Fade(dt);
        m_lineLeft = std::max(0.0f, m_lineLeft - dt);
        m_here = m_place.empty() || std::find(places.begin(), places.end(), m_place) != places.end();
        const bool answered = m_here && !m_prompt.empty() && std::find(keys.begin(), keys.end(), m_prompt) != keys.end();
        std::vector<const Step*> steps;
        m_run.Advance(dt, places, answered ? keys : std::vector<std::string>{}, steps);
        if (answered)
        {
            m_prompt.clear();
            m_place.clear();
        }
        for (const Step* s : steps)
        {
            Do(*s, out);
        }
    }

    float Black() const
    {
        return m_black;
    }

    /// The time on the black or over the picture; null for none.
    const Step* Card() const
    {
        return m_card;
    }

    /// The line said now; null for none.
    const Step* Line() const
    {
        return m_lineLeft > 0.0f ? m_line : nullptr;
    }

    float LineAlpha() const
    {
        return std::min(1.0f, m_lineLeft / kLineFade);
    }

    /// The key told now ("use"), empty for none.
    std::string Prompt() const
    {
        return m_here ? m_prompt : std::string();
    }

    /// The verb of that prompt as the table has it, empty for the key's first one.
    const std::string& PromptVerb() const
    {
        return m_verb;
    }

    /// The number of the beat (DESIGN 5.1) whose step was done last.
    int Beat() const
    {
        return m_beat;
    }

    /// Whether the player is stopped.
    bool Locked() const
    {
        return m_locked;
    }

  private:
    void Fade(float dt)
    {
        if (m_fadeLeft <= dt)
        {
            m_black = m_blackEnd;
            m_fadeLeft = 0.0f;
            return;
        }
        m_black += (m_blackEnd - m_black) * dt / m_fadeLeft;
        m_fadeLeft -= dt;
    }

    void FadeTo(float end, float seconds)
    {
        m_blackEnd = end;
        m_fadeLeft = seconds;
        if (seconds <= 0.0f)
        {
            m_black = end;
        }
    }

    void Do(const Step& s, std::vector<const Step*>& out)
    {
        m_beat = s.beat;
        switch (s.act)
        {
        case Act::Card:
            m_card = &s;
            FadeTo(1.0f, 0.0f); // a card is on black
            break;
        case Act::Caption:
            m_card = &s;
            break;
        case Act::FadeOut:
            m_card = nullptr;
            FadeTo(1.0f, s.fade);
            break;
        case Act::FadeIn:
            m_card = nullptr;
            FadeTo(0.0f, s.fade);
            break;
        case Act::Line:
            m_line = &s;
            m_lineLeft = LineSeconds(s.line);
            break;
        case Act::Prompt:
            m_prompt = s.arg;
            m_verb = s.line;
            m_place = s.wait == Wait::Place ? s.waitName : std::string();
            break;
        case Act::Lock:
        case Act::Free:
            m_locked = s.act == Act::Lock;
            break;
        case Act::Shot:
        case Act::Turn:
        case Act::Props:
        case Act::Sound:
        case Act::Silence:
        case Act::Learn:
            out.push_back(&s);
            break;
        }
    }

    BeatRun m_run;
    float m_black = 0.0f;
    float m_blackEnd = 0.0f;
    float m_fadeLeft = 0.0f;
    const Step* m_card = nullptr;
    const Step* m_line = nullptr;
    float m_lineLeft = 0.0f;
    std::string m_prompt;
    std::string m_verb;
    int m_beat = 0;
    std::string m_place; ///< of the prompt; empty: anywhere
    bool m_here = true;
    bool m_locked = false;
};

} // namespace dl::beats
