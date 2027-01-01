// test_sound.cpp - the sums of the sound and its list (src/sound/Mix.h, Wav.h, SoundList.h; data/sounds.tsv; no
// window, no sound device).
// Why: what the ear would catch late (a dip in the middle of a crossfade, a click where a loop wraps, a file read as
// noise, a beat playing a sound nobody listed) is caught here; the XAudio2 voices themselves are checked by the game's
// silent --sound-test.
// What is checked:
//   1. the volumes, the crossfade and the sea's reach of the config: read, held to their ranges, the defaults where a key is
//      not written and equal to config/default.ini
//   2. the crossfade: one moment at full and the rest silent after a jump; while fading the power of the loops adds up
//      to 1 at every step; the end exact; a change of moment mid-fade with no jump; a fade of 0 seconds at once
//   3. the distance: full within the inner radius, silent from the outer, a quarter half-way, never rising; the gain
//      of a voice: a sound played once silent out of its moment, a point by its moment and its distance
//   4. the test tones: a loop of whole cycles (its end meets its start), a beep that starts and ends at 0, their peak
//   5. a WAV: mono and stereo read, WAVE_FORMAT_EXTENSIBLE of PCM read, a chunk that is no fmt or data stepped over;
//      not a WAV, 8 bits, floats (plain or extensible), an extensible fmt too short, a chunk past the end, data before
//      fmt, no samples refused with the WAV given back as it was
//   6. the list: its rows checked (faults refused with the line); the real file: one ambience loop for each moment,
//      every sound the table of beats plays in it as once or point (Play starts those), every file named in it that is made read
//   7. a sound that plays by itself: once after its seconds, or again and again within its span, and not after its moment
//   8. the feet: a fall heard once however long its frame lasts, a landing on both feet as one step; the eight steps of a
//      file each taken once before one comes again
//   9. the ground: the wood, the slab under the feet, the map of the ground elsewhere; a footstep in the list for each, dry and wet
//  10. the coast: found between land and water, quay and rock apart, and on which side it lies; the roof's gain and filter
//  11. the direction: the ear on the side of the source louder at the same power, the highs lost by distance and behind, the room
//      that the ambience makes
// Returns 1 when a check fails.

#include "check.h"
#include "scene/Beats.h"
#include "sound/Mix.h"
#include "sound/Shore.h"
#include "sound/SoundList.h"
#include "sound/Steps.h"
#include "sound/Timer.h"
#include "sound/Wav.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <random>
#include <set>
#include <string>
#include <vector>

namespace
{

using dl::day::Moment;
using dl::sound::Crossfade;
using dl::sound::DistanceGain;

bool Near(float a, float b, float tolerance = 1.0e-5f)
{
    return std::fabs(a - b) <= tolerance;
}

void TestVolumes()
{
    dl::Config config;
    config.ParseString("[sound]\nmaster = 0.5\nmusic = 1.5\neffects = -0.2\n");
    const dl::sound::Volumes v = dl::sound::ReadVolumes(config);
    CHECK(Near(v.master, 0.5f) && Near(v.music, 1.0f) && Near(v.effects, 0.0f));
    CHECK(Near(v.ambience, dl::sound::Volumes{}.ambience)); // not written: the default
    config.ParseString("[sound]\ncrossfade_seconds = 90\n");
    CHECK(Near(dl::sound::ReadCrossfadeSeconds(config), 30.0f)); // held to its range
    // the reach of the sea: the outer at least a metre beyond the inner, so the fall is never a step from 1 to 0
    config.ParseString("[sound]\nsea_inner = 10\nsea_outer = 4\n");
    CHECK(Near(dl::sound::ReadSeaReach(config).inner, 10.0f) && Near(dl::sound::ReadSeaReach(config).outer, 11.0f));
    // the defaults of the code are those of config/default.ini
    dl::Config shipped;
    CHECK(shipped.LoadFile("config/default.ini").errors.empty());
    const dl::sound::Volumes sv = dl::sound::ReadVolumes(shipped);
    const dl::sound::Volumes cv;
    CHECK(Near(sv.master, cv.master) && Near(sv.ambience, cv.ambience) && Near(sv.music, cv.music) &&
          Near(sv.effects, cv.effects));
    CHECK(Near(dl::sound::ReadCrossfadeSeconds(shipped), dl::sound::kCrossfadeSeconds));
    CHECK(Near(dl::sound::ReadSeaReach(shipped).inner, dl::sound::SeaReach{}.inner) &&
          Near(dl::sound::ReadSeaReach(shipped).outer, dl::sound::SeaReach{}.outer));
    CHECK(shipped.Has("sound", "crossfade_seconds") && shipped.Has("sound", "sea_outer")); // the keys are there
}

float Power(const Crossfade& f)
{
    float sum = 0.0f;
    for (Moment m : {Moment::Night, Moment::Noon, Moment::Evening})
    {
        sum += f.Gain(m) * f.Gain(m);
    }
    return sum;
}

void TestCrossfade()
{
    Crossfade f;
    f.Jump(Moment::Noon);
    CHECK(Near(f.Gain(Moment::Noon), 1.0f) && Near(f.Gain(Moment::Night), 0.0f) && Near(f.Gain(Moment::Evening), 0.0f));
    // noon to evening over 2 s in frames of 0.1 s: the power stays 1 at every frame; a quarter of the way the evening
    // at sin(pi / 8) and noon at cos(pi / 8), which a straight fade of the gains held to a power of 1 misses (0.316
    // and 0.949); half-way both at sin(pi / 4)
    f.Show(Moment::Evening);
    bool steady = true;
    for (int i = 0; i < 10; ++i)
    {
        f.Advance(0.1f, 2.0f);
        steady = steady && Near(Power(f), 1.0f, 1.0e-4f);
        if (i == 4)
        {
            CHECK(Near(f.Gain(Moment::Noon), 0.9238795f, 1.0e-4f) &&
                  Near(f.Gain(Moment::Evening), 0.3826834f, 1.0e-4f));
        }
    }
    CHECK(steady);
    CHECK(Near(f.Gain(Moment::Noon), 0.7071068f, 1.0e-4f) && Near(f.Gain(Moment::Evening), 0.7071068f, 1.0e-4f));
    // a change to the night mid-fade: three loops heard, still at a power of 1; no gain jumps from one frame to the
    // next, and the night comes in full
    f.Show(Moment::Night);
    float before[3] = {f.Gain(Moment::Night), f.Gain(Moment::Noon), f.Gain(Moment::Evening)};
    bool smooth = true;
    bool three = true;
    for (int i = 0; i < 200; ++i)
    {
        f.Advance(0.02f, 2.0f);
        three = three && Near(Power(f), 1.0f, 1.0e-4f);
        const float now[3] = {f.Gain(Moment::Night), f.Gain(Moment::Noon), f.Gain(Moment::Evening)};
        for (int k = 0; k < 3; ++k)
        {
            smooth = smooth && std::fabs(now[k] - before[k]) < 0.05f; // a step of 0.01 in level: a gain < 0.03
            before[k] = now[k];
        }
    }
    CHECK(smooth && three);
    CHECK(Near(f.Gain(Moment::Night), 1.0f) && Near(f.Gain(Moment::Noon), 0.0f) && Near(f.Gain(Moment::Evening), 0.0f));
    // a fade of 0 seconds: at once
    f.Show(Moment::Noon);
    f.Advance(0.016f, 0.0f);
    CHECK(Near(f.Gain(Moment::Noon), 1.0f) && Near(f.Gain(Moment::Night), 0.0f));
}

void TestDistance()
{
    CHECK(Near(DistanceGain(0.0f, 4.0f, 40.0f), 1.0f) && Near(DistanceGain(4.0f, 4.0f, 40.0f), 1.0f));
    CHECK(Near(DistanceGain(40.0f, 4.0f, 40.0f), 0.0f) && Near(DistanceGain(100.0f, 4.0f, 40.0f), 0.0f));
    CHECK(Near(DistanceGain(22.0f, 4.0f, 40.0f), 0.25f)); // half-way: (1/2)^2
    bool falling = true;
    float last = 1.0f;
    for (float d = 0.0f; d <= 50.0f; d += 0.5f)
    {
        const float g = DistanceGain(d, 4.0f, 40.0f);
        falling = falling && g <= last;
        last = g;
    }
    CHECK(falling);
    CHECK(Near(DistanceGain(3.0f, 3.0f, 3.0f), 1.0f) && Near(DistanceGain(3.5f, 3.0f, 3.0f), 0.0f)); // no division by 0
}

void TestVoiceGain()
{
    using dl::sound::SoundInfo;
    using dl::sound::VoiceGain;
    SoundInfo thunder; // played once, of the night
    thunder.kind = SoundInfo::Kind::Once;
    thunder.anyMoment = false;
    thunder.moment = Moment::Night;
    SoundInfo shutter; // played once, of any moment
    shutter.kind = SoundInfo::Kind::Once;
    SoundInfo radio; // a point of the night
    radio.kind = SoundInfo::Kind::Point;
    radio.anyMoment = false;
    radio.moment = Moment::Night;
    SoundInfo step;
    step.kind = SoundInfo::Kind::Step;
    Crossfade f;
    f.Jump(Moment::Noon);
    // at noon the night's sound played once is silent; the sound of any moment is heard
    CHECK(Near(VoiceGain(thunder, f, 1.0f), 0.0f) && Near(VoiceGain(shutter, f, 1.0f), 1.0f));
    CHECK(Near(VoiceGain(radio, f, 1.0f), 0.0f) && Near(VoiceGain(step, f, 0.7f), 0.7f));
    f.Jump(Moment::Night);
    CHECK(Near(VoiceGain(thunder, f, 0.5f), 1.0f) && Near(VoiceGain(radio, f, 0.5f), 0.5f));
}

void TestTones()
{
    CHECK(Near(dl::sound::ToneFrequency(0), 220.0f, 1.0e-3f) && Near(dl::sound::ToneFrequency(12), 440.0f, 1.0e-3f));
    // a loop: whole cycles, so the step from its last sample to its first is no larger than any step inside it
    const std::vector<std::int16_t> loop = dl::sound::Tone(233.0f, 2.0f, 48000, 0.25f, true);
    CHECK(loop.size() == 96000);
    int widest = 0;
    for (std::size_t i = 1; i < loop.size(); ++i)
    {
        widest = std::max(widest, std::abs(loop[i] - loop[i - 1]));
    }
    CHECK(std::abs(loop.front() - loop.back()) <= widest);
    // 233.2 Hz does not fit 2 s whole (466.4 cycles): it moves to the nearest that does, 466 cycles, 233 Hz
    const std::vector<std::int16_t> moved = dl::sound::Tone(233.2f, 2.0f, 48000, 0.25f, true);
    CHECK(moved == loop);
    // a beep: from 0 to 0, its peak at the gain
    const std::vector<std::int16_t> beep = dl::sound::Tone(440.0f, 0.4f, 48000, 0.25f, false);
    int peak = 0;
    for (std::int16_t s : beep)
    {
        peak = std::max(peak, std::abs(static_cast<int>(s)));
    }
    CHECK(beep.size() == 19200 && beep.front() == 0 && beep.back() == 0);
    CHECK(peak <= 8192 && peak > 8000); // 0.25 of 32767
}

/// A WAV in bytes: `format`, `channels`, `bits`, a chunk of `extra` before the data, and `samples`.
std::vector<std::uint8_t> Wav(int format, int channels, int bits, const std::vector<std::int16_t>& samples,
                              bool extra = false, bool dataFirst = false)
{
    std::vector<std::uint8_t> out;
    const auto u32 = [&out](std::uint32_t v)
    {
        for (int i = 0; i < 4; ++i)
        {
            out.push_back(static_cast<std::uint8_t>(v >> (8 * i)));
        }
    };
    const auto u16 = [&out](std::uint32_t v)
    {
        out.push_back(static_cast<std::uint8_t>(v));
        out.push_back(static_cast<std::uint8_t>(v >> 8));
    };
    const auto text = [&out](const char* four) { out.insert(out.end(), four, four + 4); };
    text("RIFF");
    u32(0); // the RIFF size, not read
    text("WAVE");
    const auto data = [&]()
    {
        text("data");
        u32(static_cast<std::uint32_t>(samples.size() * 2));
        for (std::int16_t s : samples)
        {
            u16(static_cast<std::uint16_t>(s));
        }
    };
    if (dataFirst)
    {
        data();
    }
    text("fmt ");
    u32(16);
    u16(static_cast<std::uint32_t>(format));
    u16(static_cast<std::uint32_t>(channels));
    u32(44100);
    u32(static_cast<std::uint32_t>(44100 * channels * bits / 8));
    u16(static_cast<std::uint32_t>(channels * bits / 8));
    u16(static_cast<std::uint32_t>(bits));
    if (extra)
    {
        text("LIST");
        u32(3); // odd: one byte of padding follows
        out.insert(out.end(), {'a', 'b', 'c', 0});
    }
    if (!dataFirst)
    {
        data();
    }
    return out;
}

/// A WAV written as WAVE_FORMAT_EXTENSIBLE: the fmt chunk 40 bytes long, its subformat GUID starting with `subformat`
/// (1: PCM, 3: floats).
std::vector<std::uint8_t> Extensible(std::uint8_t subformat, const std::vector<std::int16_t>& samples)
{
    std::vector<std::uint8_t> out = Wav(0xFFFE, 1, 16, samples); // "fmt " at 12, its size at 16, its 16 bytes at 20
    out[16] = 40;
    const std::vector<std::uint8_t> more = {22, 0, 16, 0, 4, 0, 0, 0, // the size of the rest, valid bits, channel mask
                                            subformat, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x00,
                                            0x80, 0x00, 0x00, 0xAA, 0x00, 0x38, 0x9B, 0x71};
    out.insert(out.begin() + 36, more.begin(), more.end());
    return out;
}

void TestWav()
{
    dl::sound::Wave w;
    std::string error;
    CHECK(dl::sound::ParseWav(Wav(1, 1, 16, {0, 1000, -1000, 32767}), w, error));
    CHECK(w.channels == 1 && w.rate == 44100 && w.samples == std::vector<std::int16_t>({0, 1000, -1000, 32767}));
    // WAVE_FORMAT_EXTENSIBLE with the PCM subformat reads as plain PCM
    CHECK(dl::sound::ParseWav(Extensible(1, {7, -7}), w, error) && w.channels == 1 &&
          w.samples == std::vector<std::int16_t>({7, -7}));
    CHECK(dl::sound::ParseWav(Wav(1, 2, 16, {1, 2, 3, 4}, true), w, error) && w.channels == 2 && w.samples.size() == 4);
    // refused, the wave as it was
    std::vector<std::uint8_t> notWav = Wav(1, 1, 16, {5});
    notWav[0] = 'X';
    std::vector<std::uint8_t> past = Wav(1, 1, 16, {5, 6});
    past.resize(past.size() - 2); // the data chunk says 4 bytes, 2 are there
    const std::vector<std::uint8_t> bad[] = {notWav, Wav(1, 1, 8, {5}), Wav(3, 1, 16, {5}), past,
                                             Wav(1, 1, 16, {5}, false, true), Wav(1, 2, 16, {5, 6, 7}),
                                             Wav(1, 1, 16, {}), Extensible(3, {5}), Wav(0xFFFE, 1, 16, {5})};
    for (const std::vector<std::uint8_t>& b : bad)
    {
        CHECK(!dl::sound::ParseWav(b, w, error) && !error.empty() && w.channels == 2 && w.samples.size() == 4);
    }
    // a file named in UTF-8 outside the ANSI code page (a kanji, written as its bytes) is opened by that name
    const std::string name = "build/tests/wav_\xE9\x88\xB4.wav";
    const std::filesystem::path file(std::u8string(name.begin(), name.end()));
    std::filesystem::create_directories(file.parent_path());
    {
        const std::vector<std::uint8_t> bytes = Wav(1, 1, 16, {0, 1000});
        std::ofstream out(file, std::ios::binary);
        out.write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
    }
    dl::sound::Wave loaded;
    CHECK(dl::sound::LoadWav(name, loaded, error) && loaded.samples.size() == 2);
    std::filesystem::remove(file);
}

void TestList()
{
    dl::sound::SoundList list;
    std::string error;
    CHECK(list.Parse("# sounds\nrain\tloop\tambience\tnight\t\t\tthe rain\nbell\tonce\teffects\tnoon\t25-60\tbell.wav\ta bell\n",
                     error));
    CHECK(list.Sounds().size() == 2 && list.Find("bell") != nullptr && list.Find("bell")->file == "bell.wav");
    CHECK(list.Find("rain")->kind == dl::sound::SoundInfo::Kind::Loop && list.Find("rain")->moment == Moment::Night);
    const dl::sound::SoundInfo* bell = list.Find("bell");
    CHECK(bell != nullptr && Near(bell->playsFrom, 25.0f) && Near(bell->playsTo, 60.0f) && bell->playsAgain);
    const char* faults[] = {
        "rain\tloop\tambience\tnight\t\tthe rain\n",          // six columns
        "the rain\tloop\tambience\tnight\t\t\tthe rain\n",    // not a name
        "bell\tonce\teffects\t*\t\t\ta bell\n",               // a name twice (after the good row)
        "rain\thum\tambience\tnight\t\t\tthe rain\n",         // no such kind
        "rain\tloop\tvoices\tnight\t\t\tthe rain\n",          // no such bus
        "rain\tloop\tambience\tdawn\t\t\tthe rain\n",         // no such moment
        "rain\tloop\teffects\tnight\t\t\tthe rain\n",         // a loop is ambience
        "rain\tloop\tambience\t*\t\t\tthe rain\n",            // a loop is of one moment
        "rain\tonce\teffects\t*\t\train.mp3\tthe rain\n",     // not a WAV
        "rain\tonce\teffects\t*\t\t\t\n",                     // what it is, not written
        "rain\tonce\teffects\tnight\tsoon\t\tthe rain\n",     // plays is no number
        "rain\tonce\teffects\tnight\t60-25\t\tthe rain\n",    // its span runs backward
        "rain\tonce\teffects\t*\t25-60\t\tthe rain\n",        // by itself, but in no moment
        "rain\tloop\tambience\tnight\t3\t\tthe rain\n",       // a loop does not wait
    };
    for (const char* f : faults)
    {
        CHECK(!list.Parse(std::string("bell\tonce\teffects\t*\t\t\ta bell\n") + f, error) &&
              error.find("line 2:") == 0 && list.Sounds().empty());
    }
    // the real list
    const bool loaded = list.Load("data/sounds.tsv", error);
    CHECK(loaded);
    if (!loaded)
    {
        std::printf("  %s\n", error.c_str());
    }
    for (Moment m : {Moment::Night, Moment::Noon, Moment::Evening})
    {
        int loops = 0;
        for (const dl::sound::SoundInfo& s : list.Sounds())
        {
            loops += s.kind == dl::sound::SoundInfo::Kind::Loop && s.moment == m ? 1 : 0;
        }
        CHECK(loops == 1);
    }
    int notMade = 0; // the computed WAVs are not in git (tools/sound/make.py): one that is there must be read, one that is not is told
    for (const dl::sound::SoundInfo& s : list.Sounds())
    {
        dl::sound::Wave wave;
        const bool computed = s.file.starts_with("sounds/"); // one cut from a recording is in git and must be there
        if (computed && !std::filesystem::exists("data/" + s.file))
        {
            ++notMade;
            continue;
        }
        if (!s.file.empty() && !dl::sound::LoadWav("data/" + s.file, wave, error))
        {
            std::printf("  line %d: %s\n", s.row, error.c_str());
            CHECK(false);
        }
        // a file of footsteps splits into its steps with nothing left over
        CHECK(s.kind != dl::sound::SoundInfo::Kind::Step ||
              wave.samples.size() % static_cast<std::size_t>(dl::sound::kStepsInFile * wave.channels) == 0);
    }
    if (notMade > 0)
    {
        std::printf("  %d sounds have no file yet and were not read: python tools/sound/make.py\n", notMade);
    }
    dl::beats::Beats beats;
    std::string beatsText;
    CHECK(dl::tsv::ReadFile("data/beats.tsv", beatsText, error));
    dl::talk::Talks allPeople;
    CHECK(allPeople.Load("data/people.tsv", "data/talk.tsv", error) && beats.Parse(beatsText, allPeople, error));
    // every sound a beat plays is listed, and is one that Play starts: a loop is the moment's, a step not made
    const std::vector<std::string> played = beats.Names(dl::beats::Act::Sound);
    for (const std::string& name : beats.Names(dl::beats::Act::Silence)) // what a beat breaks off, a beat has played
    {
        const dl::sound::SoundInfo* s = list.Find(name);
        CHECK(s != nullptr && s->kind == dl::sound::SoundInfo::Kind::Point && std::count(played.begin(), played.end(), name) == 1);
    }
    for (const std::string& name : played)
    {
        const dl::sound::SoundInfo* s = list.Find(name);
        if (s == nullptr || s->kind == dl::sound::SoundInfo::Kind::Loop || s->kind == dl::sound::SoundInfo::Kind::Step)
        {
            std::printf("  the table of beats plays %s, which data/sounds.tsv does not list as once or point\n",
                        name.c_str());
            CHECK(false);
        }
    }
}

/// What is heard of a photo: nothing without one, more and brighter with every step nearer, open only at the match, and gone soon after.
void TestPhotoHeard()
{
    const auto settled = [](float clear, bool matched)
    {
        dl::sound::PhotoHeard h;
        for (int i = 0; i < 180; ++i)
        {
            h.Follow(clear, matched, 1.0f / 60.0f);
        }
        return h;
    };
    CHECK(settled(0.0f, false).Gain() == 0.0f);
    float gain = 0.0f;
    float cutoff = 600.0f;
    for (const float clear : {0.1f, 0.3f, 0.6f, 1.0f})
    {
        const dl::sound::PhotoHeard h = settled(clear, false);
        CHECK(h.Gain() > gain && h.Cutoff() > cutoff);
        gain = h.Gain();
        cutoff = h.Cutoff();
    }
    dl::sound::PhotoHeard h = settled(1.0f, true);
    CHECK(gain < 0.61f && cutoff < 3600.0f && h.Gain() > 0.99f && h.Cutoff() > 7900.0f); // the match still opens it
    h.Follow(0.0f, false, 1.0f / 60.0f);
    CHECK(h.Gain() > 0.8f); // no click
    for (int i = 0; i < 150; ++i)
    {
        h.Follow(0.0f, false, 1.0f / 60.0f);
    }
    CHECK(h.Gain() == 0.0f);
}

void TestTimer()
{
    std::mt19937 random(1);
    dl::sound::SoundInfo bell;
    bell.playsFrom = bell.playsTo = 4.0f;
    dl::sound::Timer timer;
    CHECK(!timer.Take(bell, 100.0f, random)); // its moment is not shown
    timer.Begin(bell, random);
    int rung = 0;
    for (int i = 0; i < 200; ++i)
    {
        rung += timer.Take(bell, 0.1f, random) ? 1 : 0;
        CHECK(i != 38 || rung == 0); // 3.9 s
    }
    CHECK(rung == 1);
    dl::sound::SoundInfo thunder;
    thunder.playsFrom = 25.0f;
    thunder.playsTo = 60.0f;
    thunder.playsAgain = true;
    timer.Begin(thunder, random);
    float since = 0.0f;
    int heard = 0;
    for (int i = 0; i < 6000; ++i) // ten minutes
    {
        since += 0.1f;
        if (timer.Take(thunder, 0.1f, random))
        {
            CHECK(since > 24.8f && since < 60.3f);
            since = 0.0f;
            ++heard;
        }
    }
    CHECK(heard >= 9 && heard <= 24);
    timer.End();
    CHECK(!timer.Take(thunder, 100.0f, random));
    timer.Begin(dl::sound::SoundInfo{}, random); // a sound that the game plays
    CHECK(!timer.Take(dl::sound::SoundInfo{}, 100.0f, random));
}

void TestFeet()
{
    dl::sound::StepPick feet;
    std::set<int> slots;
    CHECK(!feet.Take(false, false));
    for (int i = 0; i < 8; ++i)
    {
        CHECK(feet.Take(i % 2 == 0, i % 2 == 1));
        CHECK(!feet.Take(i % 2 == 0, i % 2 == 1)); // the same fall seen again
        CHECK(!feet.Take(false, false));
        CHECK(feet.Pitch() >= 0.95f && feet.Pitch() <= 1.051f);
        slots.insert(feet.Slot(1.5f));
        CHECK(feet.Slot(4.4f) == feet.Slot(1.5f) + 8); // the run's steps lie behind the walk's
    }
    CHECK(slots.size() == 8);
    const int before = feet.Slot(1.5f);
    CHECK(feet.Take(true, true) && feet.Slot(1.5f) == (before + 3) % 8); // a landing on both feet is one step
    CHECK(dl::sound::StepGain(0.5f) < dl::sound::StepGain(4.0f) && Near(dl::sound::StepGain(50.0f), 1.0f));
    CHECK(dl::sound::StepGain(0.0f, true) > dl::sound::StepGain(1.0f));
}

void TestGround()
{
    // a square of boards 1 m up over grass in the west and paving in the east
    dl::town::TownData town;
    town.materials.resize(2);
    town.materials[0].name = "stone 1";
    town.materials[1].name = "wood 3";
    town.vertices = {{-1, 1, -1}, {-1, 1, 1}, {1, 1, 1}, {1, 1, -1}};
    dl::town::Polygon boards;
    boards.material = 1;
    boards.count = 4;
    town.polygons.push_back(boards);
    town.ground.texel = 10.0f;
    town.ground.x0 = -10.0f;
    town.ground.z0 = -5.0f;
    town.ground.nx = 2;
    town.ground.nz = 1;
    town.ground.texels = {0, 0, 5, 0};
    dl::sound::Soles soles;
    std::string fault;
    CHECK(soles.Load("data/soles.tsv", fault) && soles.GroundRows() == dl::kGroundKinds);
    CHECK(soles.OfMaterial("wood 3") == static_cast<int>(dl::sound::Sole::Wood) && soles.OfMaterial("cloth 1") == dl::sound::Soles::kNone);
    CHECK(soles.OfMaterial("studio leaf") == dl::sound::Soles::kNone && soles.OfMaterial("velvet 1") == dl::sound::Soles::kMissing);
    for (const char* bad : {"material\tvelvet\tsoft\t\n", "material\tvelvet\twood\n", "ground\tgrass\t-\t\n", "floor\tgrass\tgrass\t\n"})
    {
        CHECK(!soles.Parse(bad, fault) && fault.find("line 1:") == 0 && soles.GroundRows() == dl::kGroundKinds);
    }
    dl::sound::Floors floors;
    using dl::sound::Sole;
    CHECK(floors.Under({0.5f, 1.05f, 0.0f}, 0, false) == Sole::Stone); // nothing built yet
    floors.Build(town, soles);
    CHECK(floors.Under({0.5f, 1.05f, 0.0f}, 0, false) == Sole::Wood);
    CHECK(floors.Under({0.5f, 0.0f, 0.0f}, 0, false) == Sole::Stone); // under the boards
    CHECK(floors.Under({5.0f, 1.0f, 0.0f}, 0, false) == Sole::Stone);
    CHECK(floors.Under({-5.0f, 0.0f, 0.0f}, 0, false) == Sole::Grass);
    CHECK(floors.Under({-5.0f, 3.0f, 0.0f}, 0, true) == Sole::Wood); // the floor of a house on the grass
    CHECK(floors.Under({500.0f, 0.0f, 0.0f}, 0, false) == Sole::Stone); // off the map
    // a slab of the hand-made town over the grass, in one prop state: stone there, and not what the map has under it
    dl::town::ArtMesh slab;
    slab.states = 1;
    slab.vertices.resize(3);
    slab.vertices[0].position = {-6, 0.05f, -1};
    slab.vertices[1].position = {-6, 0.05f, 3};
    slab.vertices[2].position = {-2, 0.05f, -1};
    slab.indices = {0, 1, 2};
    town.art.push_back(slab);
    floors.Build(town, soles);
    CHECK(floors.Under({-5.0f, 0.0f, 0.0f}, 0, false) == Sole::Stone);
    CHECK(floors.Under({-5.0f, 0.0f, 0.0f}, 1, false) == Sole::Grass);
    CHECK(floors.Under({-5.0f, 1.0f, 0.0f}, 0, false) == Sole::Grass); // a metre above it
    // every ground has a sound of its own, dry and in the rain
    using dl::sound::StepName;
    CHECK(std::string(StepName(Sole::Stone, true)) == "step_stone_wet" && std::string(StepName(Sole::Grass, true)) == "step_mud");
    dl::sound::SoundList list;
    std::string error;
    CHECK(list.Load("data/sounds.tsv", error));
    for (int i = 0; i < static_cast<int>(Sole::Count); ++i)
    {
        for (const bool wet : {false, true})
        {
            const dl::sound::SoundInfo* s = list.Find(StepName(static_cast<Sole>(i), wet));
            CHECK(s != nullptr && s->kind == dl::sound::SoundInfo::Kind::Step && !s->file.empty());
        }
    }
}

void TestBearing()
{
    using namespace dl::sound;
    const dl::Vec3 right{1, 0, 0}; // a view to the north (+Z)
    const dl::Vec3 ears{0, 1.5f, 0};
    const Bearing east = BearingOf(TowardPoint(ears, {10, 0, 0}), right);
    CHECK(Near(east.right, 1.0f) && Near(east.behind, 0.0f));
    CHECK(Near(BearingOf(TowardPoint(ears, {-10, 9, 0}), right).right, -1.0f)); // the height does not turn it
    const Bearing south = BearingOf(TowardPoint(ears, {0, 0, -10}), right);
    CHECK(Near(south.right, 0.0f) && Near(south.behind, 1.0f));
    CHECK(Near(BearingOf(TowardPoint(ears, {0, 0, 10}), right).behind, 0.0f));
    // the view turned east: what lies south is at the right
    CHECK(Near(BearingOf(TowardPoint(ears, {0, 0, -10}), {0, 0, -1}).right, 1.0f));
    CHECK(BearingOf(TowardPoint(ears, {0.5f, 0, 0}), right).right < 0.3f); // stood upon: the middle
    // the ears: even in the middle, the right one louder for the right, the power the same everywhere
    CHECK(Near(EarsOf(0.0f).left, 1.0f) && Near(EarsOf(0.0f).right, 1.0f));
    for (float at = -1.0f; at <= 1.0f; at += 0.25f)
    {
        const Ears e = EarsOf(at);
        CHECK(Near(e.left * e.left + e.right * e.right, 2.0f) && e.left > 0.2f && e.right > 0.2f);
        CHECK(at == 0.0f || (e.right > e.left) == (at > 0.0f));
    }
    // the highs: all of them close by, fewer far off, fewer still behind
    CHECK(Near(PointCutoff(2.0f, 3.0f, 45.0f, 0.0f), 8000.0f));
    CHECK(PointCutoff(30.0f, 3.0f, 45.0f, 0.0f) < PointCutoff(10.0f, 3.0f, 45.0f, 0.0f));
    CHECK(Near(PointCutoff(2.0f, 3.0f, 45.0f, 1.0f), 4000.0f));
    CHECK(PointCutoff(99.0f, 3.0f, 45.0f, 1.0f) > 600.0f);
    // the room for a sound that leads: none without one, 5 dB at most
    CHECK(Near(RoomGain(0.0f), 1.0f) && RoomGain(0.1f) < 0.9f && RoomGain(1.0f) > 0.55f);
}

void TestShore()
{
    // land in the west, water in the east; the ground is a quay in the south
    dl::ShoreMap shore;
    shore.texel = 1.0f;
    shore.step = 0.1f;
    shore.nx = 6;
    shore.nz = 20;
    for (int i = 0; i < 6 * 20; ++i)
    {
        shore.distances.push_back(i % 6 < 3 ? std::uint8_t{0} : std::uint8_t{5});
    }
    dl::GroundMap ground;
    ground.texel = 1.0f;
    ground.nx = 6;
    ground.nz = 20;
    for (int i = 0; i < 6 * 20; ++i)
    {
        ground.texels.push_back(i / 6 < 8 ? std::uint8_t{7} : std::uint8_t{1});
        ground.texels.push_back(0);
    }
    dl::sound::Shore coast;
    CHECK(coast.Quay({0, 0, 0}).distance >= dl::sound::Shore::kFar * 0.99f); // no coast yet: far
    coast.Build(shore, ground, 0.0f);
    CHECK(coast.QuayPoints() == 9 && coast.RockPoints() == 9); // rows 1 .. 9 (a quay is seen 2 m off), 10 .. 18
    CHECK(Near(coast.Quay({2.5f, 3.0f, 5.5f}).distance, 3.0f) && Near(coast.Rock({2.5f, 0.0f, 5.5f}).distance, 5.0f));
    const dl::Vec3 toward = coast.Quay({-20.0f, 0.0f, 5.5f}).toward; // the whole coast lies to the east
    CHECK(toward.x > 0.9f && toward.x <= 1.001f && std::fabs(toward.z) < 0.1f);
    CHECK(std::fabs(coast.Quay({2.5f, 0.0f, 5.5f}).toward.z) < 0.2f); // on the coast it runs to both sides
    CHECK(Near(dl::sound::RoofGain(0.0f), 1.0f) && Near(dl::sound::RoofGain(1.0f), 0.5f));
    CHECK(Near(dl::sound::OpenGain(0.0f), 0.0f) && Near(dl::sound::OpenGain(1.0f), 1.0f) && Near(dl::sound::OpenCutoff(1.0f), 8000.0f, 0.5f));
    CHECK(Near(dl::sound::RoofCutoff(0.0f), 8000.0f) && Near(dl::sound::RoofCutoff(1.0f), 900.0f, 0.01f));
}

} // namespace

void TestSoundTestCode()
{
    // --sound-test passes only with every voice heard and the engine alive to the end
    CHECK(dl::sound::SoundTestCode(0, false) == 0);
    CHECK(dl::sound::SoundTestCode(2, false) == 1);
    CHECK(dl::sound::SoundTestCode(0, true) == 1); // a lost engine fails though every voice counted samples before
}

int main()
{
    TestSoundTestCode();
    TestVolumes();
    TestCrossfade();
    TestDistance();
    TestVoiceGain();
    TestTones();
    TestWav();
    TestList();
    TestPhotoHeard();
    TestTimer();
    TestFeet();
    TestGround();
    TestBearing();
    TestShore();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
