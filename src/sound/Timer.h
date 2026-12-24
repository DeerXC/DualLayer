// Timer.h - the wait of a sound that plays by itself (docs/DESIGN.md 10.8): the bell a few seconds into the noon, the
// thunder again and again in the storm night. data/sounds.tsv gives the seconds (sound/SoundList.h, plays).
// Plain C++, no Windows: tested without a sound device (tests/test_sound.cpp).
#pragma once

#include "sound/SoundList.h"

#include <random>

namespace dl::sound
{

class Timer
{
  public:
    /// The moment of `info` begins to be shown: a wait from its span is drawn. A sound that the game plays never waits.
    void Begin(const SoundInfo& info, std::mt19937& random)
    {
        m_left = info.playsTo > 0.0f ? std::uniform_real_distribution<float>(info.playsFrom, info.playsTo + 0.001f)(random) : -1.0f;
    }

    /// Another moment is shown: nothing more until Begin.
    void End() { m_left = -1.0f; }

    /// `seconds` on; true in the frame in which the sound is due.
    bool Take(const SoundInfo& info, float seconds, std::mt19937& random)
    {
        if (m_left < 0.0f || (m_left -= seconds) > 0.0f)
        {
            return false;
        }
        End();
        if (info.playsAgain)
        {
            Begin(info, random);
        }
        return true;
    }

  private:
    float m_left = -1.0f; ///< UNITS: seconds until it plays; below 0: it does not wait
};

} // namespace dl::sound
