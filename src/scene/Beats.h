// Beats.h - the table of beats (docs/DESIGN.md 5, 12.1): the opening, the ending and the other scenes played by
// themselves, as data in data/beats.tsv. A sequence is a list of steps, and each step waits for one thing and then
// does one thing. The game plays a sequence with a BeatRun: each frame it says the seconds passed, the places the
// player stands in and the keys pressed, and is given back the steps to do now; doing them (a card, a fade, a framed
// shot, a sound, ...) is the game's part.
// Steps:   a row is one step, eight columns split by tabs:
//            sequence  its name (opening, ending); the rows of a sequence stand together, in the order played
//            beat      the number of the design's beat it belongs to (DESIGN 5.1, 5.4), or one of its own for a scene that has none
//            wait      what it waits for once the step before it is done:
//                        (empty)      nothing: done in the same frame as the step before
//                        time:S       S seconds
//                        place:NAME   the player standing in the place NAME (a place of the map data)
//                        seen         the shot of this row in sight from where she stands. The row and those after it up to the next `seen`
//                                     are a part of their own, given when she comes to where it is seen, in any order, and left out
//                                     if she leaves the moment before; what stands before the first `seen` is done at once
//                        key:NAME     the key NAME pressed: use (E), aim (the right button), shutter (the left button);
//                                     only after a step that shows its prompt (do prompt), and only by a press in a
//                                     frame after the one in which the wait began, so the prompt is on the screen first
//            do        what it does, with the columns after it:
//                        card       a time card on black: the time `arg` ("20:30") large, `line` under it small; the
//                                   picture stays black until a fade_in
//                        fade_out   the picture to black in `arg` seconds; fade_in: back from black in `arg` seconds
//                        shot       the framed shot `arg` (a pose of the map data, scene/FramedShot.h)
//                        turn       the player's own view turns to what the shot `arg` looks at: how play goes over into a scene
//                        props      one thing as `arg` says, THING=STATE ("state=festival_night", "stage=broken")
//                        sound      the sound `arg`, once
//                        silence    the sound `arg` breaks off, at once
//                        line       `line`, said by `who` (a name of data/people.tsv; empty for a caption) with `face`
//                        learn      Nagi knows the fact `arg` from now on (data/facts.tsv)
//                        prompt     the key prompt of the key `arg`; `line`: the English verb of the prompt (scene/Prompts.h),
//                                   empty for the key's first one (use: OPEN)
//                        lock       the player stops; free: the player walks again
//            arg, who, face, line  as `do` asks; a column it does not ask for stays empty
//          A line that starts with # is a comment. A fault is refused with its line number, and nothing is kept.
// Plain C++, no Windows: tested without a window (tests/test_beats.cpp).
#pragma once

#include "scene/Day.h"
#include "scene/Talk.h"
#include "scene/Tsv.h"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <string>
#include <vector>

namespace dl::beats
{

/// What a step waits for.
enum class Wait
{
    None,  ///< nothing
    Time,  ///< seconds
    Place, ///< the player in a place
    Seen,  ///< its shot in sight
    Key    ///< a key pressed
};

/// What a step does.
enum class Act
{
    Card,    ///< a time on black
    Caption, ///< a time over the picture, until the next fade
    FadeOut,
    FadeIn,
    Shot,
    Turn,
    Props,
    Sound,
    Silence,
    Line,
    Learn,
    Prompt,
    Lock,
    Free
};

/// One row of the table.
struct Step
{
    int beat = 0;
    Wait wait = Wait::None;
    float seconds = 0.0f;     ///< Wait::Time: how long
    float fade = 0.0f;        ///< Act::FadeOut, FadeIn: how long the fade takes
    std::string waitName;     ///< Wait::Place: the place; Wait::Key: the key
    Act act = Act::Line;
    std::string arg;          ///< the card's time, the shot, THING=STATE, the sound (as written)
    std::string who;          ///< Act::Line: the speaker, empty for a caption
    talk::Face face = talk::Face::Neutral;
    std::string line;         ///< Act::Line: the text; Act::Card, Act::Caption: the line under the time; Act::Prompt: its verb
    int row = 0;              ///< its line in the file
};

/// The steps of one sequence, in the order played.
struct Sequence
{
    std::string name;
    std::vector<Step> steps;
};

/// The steps of `sequence` that wait until their shot is in sight: each begins a part of its own.
inline std::vector<std::size_t> SeenParts(const Sequence& sequence)
{
    std::vector<std::size_t> out;
    for (std::size_t i = 0; i < sequence.steps.size(); ++i)
    {
        if (sequence.steps[i].wait == Wait::Seen)
        {
            out.push_back(i);
        }
    }
    return out;
}

/// The keys a step can wait for; "wound" is E held until the clockwork is wound (scene/Clockwork.h).
inline const std::vector<std::string>& Keys()
{
    static const std::vector<std::string> keys = {"use", "aim", "shutter", "wound"};
    return keys;
}

/// The table: every sequence, read and checked.
class Beats
{
  public:
    /// The table from the text of data/beats.tsv; every speaker is checked against `people` (Talks::ParsePeople read
    /// before). On a fault: false, `error` names the line, and nothing is kept.
    bool Parse(const std::string& table, const talk::Talks& people, std::string& error)
    {
        std::vector<Sequence> sequences;
        const bool ok = tsv::EachRow(table, [&](const std::vector<std::string>& cells, int number)
                                     { return AddRow(sequences, cells, number, people, error); });
        m_sequences = ok ? sequences : std::vector<Sequence>();
        return ok;
    }

    /// Parse of the file at `path`.
    bool Load(const char* path, const talk::Talks& people, std::string& error)
    {
        std::string text;
        return tsv::ReadFile(path, text, error) && Parse(text, people, error);
    }

    /// The sequence named `name`; nullptr when there is none.
    const Sequence* Find(const std::string& name) const
    {
        for (const Sequence& s : m_sequences)
        {
            if (s.name == name)
            {
                return &s;
            }
        }
        return nullptr;
    }

    const std::vector<Sequence>& Sequences() const
    {
        return m_sequences;
    }

    /// The names the steps that do `act` give in `arg` (shots, THING=STATE, sounds), each once, in the order first met.
    std::vector<std::string> Names(Act act) const
    {
        std::vector<std::string> out;
        for (const Sequence& s : m_sequences)
        {
            for (const Step& step : s.steps)
            {
                if (step.act == act)
                {
                    AddOnce(out, step.arg);
                }
            }
        }
        return out;
    }

    /// The places the steps wait for, each once.
    std::vector<std::string> Places() const
    {
        std::vector<std::string> out;
        for (const Sequence& s : m_sequences)
        {
            for (const Step& step : s.steps)
            {
                if (step.wait == Wait::Place)
                {
                    AddOnce(out, step.waitName);
                }
            }
        }
        return out;
    }

  private:
    // the columns of a row
    enum Column
    {
        kSequence,
        kBeat,
        kWait,
        kDo,
        kArg,
        kWho,
        kFace,
        kLine,
        kColumns
    };

    static void AddOnce(std::vector<std::string>& list, const std::string& name)
    {
        for (const std::string& n : list)
        {
            if (n == name)
            {
                return;
            }
        }
        list.push_back(name);
    }

    /// `text` as a number of seconds into `out`: digits with at most one point ("2", "0.5"); false for anything else
    /// ("", "2s", "-1", ".", " 2", "inf", "0x2", "1e3"), and for digits too many for a float (a 1 and 39 zeros reads as
    /// infinity). strtof alone would take the last five, and an infinite wait never ends.
    static bool ParseSeconds(const std::string& text, float& out)
    {
        int digits = 0;
        int points = 0;
        for (char c : text)
        {
            if (c >= '0' && c <= '9')
            {
                ++digits;
            }
            else if (c == '.')
            {
                ++points;
            }
            else
            {
                return false;
            }
        }
        if (digits == 0 || points > 1)
        {
            return false;
        }
        out = std::strtof(text.c_str(), nullptr);
        return std::isfinite(out);
    }

    /// Whether `text` is a time of day as a card shows it: H:MM or HH:MM, the hour 0 to 23 and the minutes 0 to 59.
    static bool IsTime(const std::string& text)
    {
        const std::size_t colon = text.find(':');
        if (colon != 1 && colon != 2)
        {
            return false;
        }
        if (text.size() != colon + 3)
        {
            return false;
        }
        for (std::size_t i = 0; i < text.size(); ++i)
        {
            if (i != colon && (text[i] < '0' || text[i] > '9'))
            {
                return false;
            }
        }
        const int hour = std::atoi(text.substr(0, colon).c_str());
        const int minutes = std::atoi(text.substr(colon + 1).c_str());
        return hour <= 23 && minutes <= 59;
    }

    /// The column `wait` into `step`; false for anything that is no wait.
    static bool ParseWait(const std::string& text, Step& step)
    {
        if (text.empty())
        {
            step.wait = Wait::None;
            return true;
        }
        if (text == "seen")
        {
            step.wait = Wait::Seen;
            return true;
        }
        const std::size_t colon = text.find(':');
        if (colon == std::string::npos)
        {
            return false;
        }
        const std::string kind = text.substr(0, colon);
        const std::string value = text.substr(colon + 1);
        if (kind == "time")
        {
            step.wait = Wait::Time;
            return ParseSeconds(value, step.seconds);
        }
        step.waitName = value;
        if (kind == "place")
        {
            step.wait = Wait::Place;
            return day::IsName(value);
        }
        if (kind == "key")
        {
            step.wait = Wait::Key;
            return IsKey(value);
        }
        return false;
    }

    static bool IsKey(const std::string& name)
    {
        for (const std::string& k : Keys())
        {
            if (k == name)
            {
                return true;
            }
        }
        return false;
    }

    /// The column `do` into `out`; false for a word that is no act.
    static bool ParseAct(const std::string& text, Act& out)
    {
        static const struct
        {
            const char* word;
            Act act;
        } kActs[] = {{"card", Act::Card},   {"caption", Act::Caption}, {"fade_out", Act::FadeOut}, {"fade_in", Act::FadeIn},
                     {"shot", Act::Shot},   {"turn", Act::Turn},      {"props", Act::Props},      {"sound", Act::Sound},
                     {"line", Act::Line},   {"prompt", Act::Prompt},    {"lock", Act::Lock},        {"learn", Act::Learn},
                     {"free", Act::Free},   {"silence", Act::Silence}};
        for (const auto& a : kActs)
        {
            if (text == a.word)
            {
                out = a.act;
                return true;
            }
        }
        return false;
    }

    /// Whether `arg` is THING=STATE, two names.
    static bool IsThingState(const std::string& arg)
    {
        const std::size_t equals = arg.find('=');
        return equals != std::string::npos && day::IsName(arg.substr(0, equals)) &&
               day::IsName(arg.substr(equals + 1));
    }

    /// The columns after `do` checked for the step's act; the reason into `why` when they do not fit it.
    static bool CheckColumns(Step& step, const std::vector<std::string>& cells, const talk::Talks& people,
                             std::string& why)
    {
        const bool noArg = cells[kArg].empty();
        const bool noSpeaker = cells[kWho].empty() && cells[kFace].empty();
        const bool noLine = cells[kLine].empty();
        switch (step.act)
        {
        case Act::Card:
        case Act::Caption:
            why = "a card is the time (H:MM) in arg and the line under it, with no speaker";
            return IsTime(step.arg) && noSpeaker;
        case Act::FadeOut:
        case Act::FadeIn:
            why = "a fade is its seconds in arg, and nothing else";
            return ParseSeconds(step.arg, step.fade) && noSpeaker && noLine;
        case Act::Shot:
        case Act::Turn:
        case Act::Sound:
        case Act::Silence:
        case Act::Learn:
            why = "a shot, a sound or a fact is a name in arg, and nothing else";
            return day::IsName(step.arg) && noSpeaker && noLine;
        case Act::Props:
            why = "props is THING=STATE in arg, and nothing else";
            return IsThingState(step.arg) && noSpeaker && noLine;
        case Act::Line:
            if (!noArg || noLine)
            {
                why = "a line is its text in line, with no arg";
                return false;
            }
            if (!step.who.empty() && people.FindPerson(step.who) == nullptr)
            {
                why = "no speaker named \"" + step.who + "\" (data/people.tsv)";
                return false;
            }
            why = "a face is neutral, smile, surprise or sorrow";
            return talk::ParseFace(cells[kFace], step.face);
        case Act::Prompt:
            why = "a prompt is a key in arg (use, aim or shutter), with no speaker";
            return IsKey(step.arg) && noSpeaker;
        case Act::Lock:
        case Act::Free:
            why = "lock and free take no columns after do";
            return noArg && noSpeaker && noLine;
        }
        return false;
    }

    /// Whether the prompt of `key` stands on the screen from the last of `steps` on, with no wait after it. A step waits before
    /// it acts, so its act is looked at first.
    /// WHY no wait and no other prompt between: BeatPlay shows one prompt and takes it away at the first press. A press
    /// during such a wait would be lost, and the player would stand before a key that nothing asks for any more.
    static bool Prompted(const std::vector<Step>& steps, const std::string& key)
    {
        for (std::size_t i = steps.size(); i > 0; --i)
        {
            const Step& step = steps[i - 1];
            if (step.act == Act::Prompt)
            {
                return step.arg == key;
            }
            if (step.wait != Wait::None)
            {
                return false;
            }
        }
        return false;
    }

    static bool AddRow(std::vector<Sequence>& sequences, const std::vector<std::string>& cells, int number,
                       const talk::Talks& people, std::string& error)
    {
        if (cells.size() != kColumns)
        {
            return tsv::Fail(error, number, "a step has eight columns split by tabs");
        }
        const std::string& name = cells[kSequence];
        if (!day::IsName(name))
        {
            return tsv::Fail(error, number, "a sequence is a name (letters, digits and _)");
        }
        if (sequences.empty() || sequences.back().name != name)
        {
            for (const Sequence& s : sequences)
            {
                if (s.name == name)
                {
                    return tsv::Fail(error, number, "the sequence " + name + " is used before, apart from its rows");
                }
            }
            sequences.push_back({name, {}});
        }
        Step step;
        step.row = number;
        const std::string& beat = cells[kBeat];
        bool digits = !beat.empty() && beat.size() <= 4; // four digits at most, so that it fits an int
        for (char c : beat)
        {
            digits = digits && c >= '0' && c <= '9';
        }
        if (!digits)
        {
            return tsv::Fail(error, number, "a beat is a number, 0 or more, in digits only");
        }
        step.beat = std::atoi(beat.c_str());
        if (!ParseWait(cells[kWait], step))
        {
            return tsv::Fail(error, number, "a wait is empty, time:S, place:NAME, seen or key:use, aim or shutter");
        }
        if (!ParseAct(cells[kDo], step.act))
        {
            return tsv::Fail(error, number,
                             "do is card, fade_out, fade_in, shot, turn, props, sound, silence, line, learn, prompt, lock or free");
        }
        if (step.wait == Wait::Seen && step.act != Act::Shot)
        {
            return tsv::Fail(error, number, "what is waited for with seen is a shot");
        }
        if (step.wait == Wait::Key && !Prompted(sequences.back().steps, step.waitName))
        {
            return tsv::Fail(error, number, "a wait for the key " + step.waitName + " comes after its prompt, with no other wait between");
        }
        step.arg = cells[kArg];
        step.who = cells[kWho];
        step.line = cells[kLine];
        std::string why;
        if (!CheckColumns(step, cells, people, why))
        {
            return tsv::Fail(error, number, why);
        }
        sequences.back().steps.push_back(step);
        return true;
    }

    std::vector<Sequence> m_sequences;
};

/// One sequence played: the steps whose wait holds are given back, frame by frame.
class BeatRun
{
  public:
    /// Plays the part of `sequence` that begins with the step `from`, up to the next one that waits to be seen; the sequence must outlive the
    /// run (the Beats it came from stays as it is).
    void Start(const Sequence& sequence, std::size_t from = 0)
    {
        m_sequence = &sequence;
        m_next = from;
        m_shown = from < sequence.steps.size() && sequence.steps[from].wait == Wait::Seen;
        m_end = from + (m_shown ? 1 : 0);
        while (m_end < sequence.steps.size() && sequence.steps[m_end].wait != Wait::Seen)
        {
            ++m_end;
        }
        m_hurried = false;
        m_clock = 0.0f;
    }

    /// Whether a sequence is started and not over. It is over at the first Advance after its last step was given:
    /// the frame that gives the last step (the ending's monologue) still plays the sequence.
    bool Playing() const
    {
        return m_sequence != nullptr;
    }

    /// Whether the part played was waiting to be seen.
    bool Shown() const
    {
        return Playing() && m_shown;
    }

    /// Whether the sequence played waits for the camera itself, raised or its shutter.
    bool WaitsForCamera() const
    {
        return Playing() && std::any_of(m_sequence->steps.begin(), m_sequence->steps.end(), [](const Step& s)
                                        { return s.wait == Wait::Key && (s.waitName == "aim" || s.waitName == "shutter"); });
    }

    /// Whether nothing but words is left, or a sound to end: they can be heard while the player does something else.
    bool OnlyWordsLeft() const
    {
        return Playing() && std::all_of(m_sequence->steps.begin() + static_cast<std::ptrdiff_t>(m_next), m_sequence->steps.begin() + static_cast<std::ptrdiff_t>(m_end),
                                        [](const Step& s) { return (s.act == Act::Line || s.act == Act::Silence) && s.wait == Wait::Time; });
    }

    /// The steps of the part played that are still to come.
    std::vector<const Step*> Left() const
    {
        std::vector<const Step*> out;
        for (std::size_t i = m_next; Playing() && i < m_end; ++i)
        {
            out.push_back(&m_sequence->steps[i]);
        }
        return out;
    }

    /// Lets the waits for time pass at once, up to the next thing that is said, shown or heard.
    void Hurry()
    {
        m_hurried = Playing();
    }

    /// One frame of `seconds`, the player in `places`, `keys` pressed in it: every step whose wait holds now is added
    /// to `out`, in order. A step that waits for nothing follows the one before in the same frame; a step that waits
    /// for time counts from the moment the one before was done, so a row of waits adds up to its sum. A key answers
    /// only the wait the run already stood at when the frame began: a press never answers a wait that began in its own
    /// frame, whose prompt is not on the screen yet, so one press answers one wait.
    void Advance(float seconds, const std::vector<std::string>& places, const std::vector<std::string>& keys,
                 std::vector<const Step*>& out)
    {
        if (!Playing())
        {
            return;
        }
        if (m_next == m_end)
        {
            m_sequence = nullptr; // the last steps were given in the frame before, and are taken
            return;
        }
        m_clock += seconds;
        const std::size_t first = m_next; // the step waited for when the frame began
        while (m_next < m_end)
        {
            const Step& step = m_sequence->steps[m_next];
            if (step.wait == Wait::Time)
            {
                if (m_hurried)
                {
                    m_clock = step.seconds;
                }
                if (m_clock < step.seconds)
                {
                    return;
                }
                m_clock -= step.seconds; // done at its own moment, which lies this much before the frame's end
            }
            else if (step.wait == Wait::Place)
            {
                if (!Has(places, step.waitName))
                {
                    return;
                }
                m_clock = 0.0f; // done at the frame's end
            }
            else if (step.wait == Wait::Key)
            {
                if (m_next != first || !Has(keys, step.waitName))
                {
                    return;
                }
                m_clock = 0.0f;
            }
            out.push_back(&step);
            ++m_next;
            m_hurried = m_hurried && (step.act == Act::Props || step.act == Act::Lock || step.act == Act::Free);
        }
    }

  private:
    static bool Has(const std::vector<std::string>& list, const std::string& name)
    {
        for (const std::string& n : list)
        {
            if (n == name)
            {
                return true;
            }
        }
        return false;
    }

    const Sequence* m_sequence = nullptr;
    std::size_t m_next = 0; ///< the step waited for
    std::size_t m_end = 0;  ///< the first step after the part played
    bool m_shown = false;   ///< it began with a step that waited to be seen
    float m_clock = 0.0f;   ///< seconds since the step before was done
    bool m_hurried = false; ///< the player has read the line
};

} // namespace dl::beats
