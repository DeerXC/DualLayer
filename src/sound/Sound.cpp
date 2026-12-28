// Sound.cpp - the game's sound on XAudio2 (sound/Sound.h; docs/DESIGN.md 10.8).
// The graph: every source voice sends to one of three submix voices (the buses), and the buses to the mastering voice.
// A volume set on a bus scales all of its sounds; the master scales all. A source's own volume is its gain of the mix
// (the crossfade for a loop, the distance for a point). The master ends in XAudio2's limiter (FXMasteringLimiter): at
// the default volumes three full-scale sources, one a bus, already sum to 0.8 * (0.6 + 0.8 + 0.9) = 1.84, and the
// limiter holds such peaks under full scale instead of letting the device clip them.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define XAUDIO2_HELPER_FUNCTIONS // XAudio2CutoffFrequencyToRadians
#include <windows.h>
#include <xapofx.h>
#include <xaudio2.h>

#include "sound/Sound.h"

#include "core/Log.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <filesystem>
#include <thread>

namespace dl::sound
{
namespace
{

constexpr float kRetrySeconds = 5.0f; ///< with no sound device: how often Start is tried again
constexpr int kRate = 48000;          ///< the rate of the buses and of the test tones
constexpr float kToneGain = 0.25f;    ///< a test tone at a quarter of full scale
constexpr float kTestInner = 3.0f;    ///< UNITS: metres: the sound test's fall-off; its listener stands at every source
constexpr float kTestOuter = 40.0f;

/// How long a test tone lasts: a sound played once is a short beep, a loop two seconds of a steady tone.
float ToneSeconds(SoundInfo::Kind kind)
{
    return kind == SoundInfo::Kind::Once ? 0.4f : 2.0f;
}

} // namespace

/// XAudio2's engine callback. OnCriticalError comes on XAudio2's own thread, and the log is the game thread's, so it
/// only keeps the error; Sound::Update logs it and Lost() tells the game.
struct EngineWatch : IXAudio2EngineCallback
{
    std::atomic<bool> lost = false;
    std::atomic<long> error = 0; ///< the HRESULT of the critical error

    void STDMETHODCALLTYPE OnProcessingPassStart() override
    {
    }
    void STDMETHODCALLTYPE OnProcessingPassEnd() override
    {
    }
    void STDMETHODCALLTYPE OnCriticalError(HRESULT e) override
    {
        error = e;
        lost = true;
    }
};

Sound::~Sound()
{
    Stop();
}

Sound::Sound() = default;

bool Sound::Start(const SoundList& list, const std::string& folder, std::string& error, bool tones, const std::string& recordings)
{
    Stop();
    m_noDevice = false;
    // S_OK or S_FALSE: this thread's COM, to be undone in Stop; RPC_E_CHANGED_MODE: COM is set up already in another
    // mode, which XAudio2 works with too, and is not this class's to undo
    m_comToUndo = SUCCEEDED(CoInitializeEx(nullptr, COINIT_MULTITHREADED));
    if (FAILED(XAudio2Create(&m_engine, 0, XAUDIO2_DEFAULT_PROCESSOR)))
    {
        error = "XAudio2 could not start";
        Stop();
        return false;
    }
    m_watch = std::make_unique<EngineWatch>();
    m_lostLogged = false;
    if (FAILED(m_engine->RegisterForCallbacks(m_watch.get())))
    {
        error = "XAudio2 would not report its errors";
        Stop();
        return false;
    }
    if (FAILED(m_engine->CreateMasteringVoice(&m_master)))
    {
        error = "no sound device";
        m_noDevice = true;
        Stop();
        return false;
    }
    if (!AddLimiter())
    {
        error = "the master's limiter could not be made";
        Stop();
        return false;
    }
    for (IXAudio2SubmixVoice*& bus : m_buses)
    {
        if (FAILED(m_engine->CreateSubmixVoice(&bus, 2, kRate, XAUDIO2_VOICE_USEFILTER))) // the roof's filter (SetAmbience)
        {
            error = "a bus could not be made";
            Stop();
            return false;
        }
    }
    std::size_t index = 0;
    std::string unread; // the files that are listed and not there, or are no such WAV
    for (const SoundInfo& listed : list.Sounds())
    {
        const std::size_t number = index++;
        auto voice = std::make_unique<Voice>();
        voice->info = listed;
        SoundInfo& info = voice->info;
        std::string fault;
        if (!info.file.empty() && !LoadWav(folder + "/" + info.file, voice->wave, fault))
        {
            unread += "\n  " + fault;
            info.file.clear(); // from here on a sound without a file
        }
        const std::string other = recordings + "/" + info.file;
        if (!recordings.empty() && !info.file.empty() && std::filesystem::exists(other))
        {
            if (!LoadWav(other, voice->recorded, fault))
            {
                unread += "\n  " + fault;
                voice->recorded = {};
            }
            else if (voice->recorded.rate != voice->wave.rate || voice->recorded.channels != voice->wave.channels)
            {
                unread += "\n  " + other + " has another rate or other channels than the computed one";
                voice->recorded = {}; // one voice plays both, and its format is fixed
            }
        }
        if (info.file.empty() && !tones)
        {
            continue;
        }
        if (info.file.empty())
        {
            voice->wave.rate = kRate;
            voice->wave.samples = Tone(ToneFrequency(number), ToneSeconds(info.kind), kRate, kToneGain,
                                       info.kind == SoundInfo::Kind::Loop || info.kind == SoundInfo::Kind::Point);
        }
        WAVEFORMATEX format{};
        format.wFormatTag = WAVE_FORMAT_PCM;
        format.nChannels = static_cast<WORD>(voice->wave.channels);
        format.nSamplesPerSec = static_cast<DWORD>(voice->wave.rate);
        format.wBitsPerSample = 16;
        format.nBlockAlign = static_cast<WORD>(format.nChannels * 2);
        format.nAvgBytesPerSec = format.nSamplesPerSec * format.nBlockAlign;
        XAUDIO2_SEND_DESCRIPTOR send{0, m_buses[static_cast<int>(info.bus)]};
        const XAUDIO2_VOICE_SENDS sends{1, &send};
        const UINT32 flags = info.kind == SoundInfo::Kind::Point ? XAUDIO2_VOICE_USEFILTER : 0u; // its highs (Place)
        if (FAILED(m_engine->CreateSourceVoice(&voice->source, &format, flags, XAUDIO2_DEFAULT_FREQ_RATIO, nullptr,
                                               &sends)))
        {
            error = "no voice for the sound " + info.name;
            Stop();
            return false;
        }
        if (info.kind == SoundInfo::Kind::Loop || info.kind == SoundInfo::Kind::Point)
        {
            voice->source->SetVolume(0.0f); // heard once its moment or its distance says so (Update)
            if (!SubmitAndStart(*voice))
            {
                error = "the sound " + info.name + " could not be started";
                voice->source->DestroyVoice();
                Stop();
                return false;
            }
        }
        m_voices.push_back(std::move(voice));
    }
    SetVolumes(m_volumes);
    DL_LOG_INFO("Sound", "XAudio2: %zu voices on 3 buses", m_voices.size());
    if (!unread.empty())
    {
        DL_LOG_WARN("Sound", "these sounds are missing (python tools/sound/make.py --if-missing makes them):%s", unread.c_str());
    }
    return true;
}

void Sound::Stop()
{
    for (const std::unique_ptr<Voice>& v : m_voices)
    {
        if (v->source != nullptr)
        {
            v->source->DestroyVoice(); // waits until the mixing thread no longer reads the voice's samples
        }
    }
    m_voices.clear();
    for (IXAudio2SubmixVoice*& bus : m_buses)
    {
        if (bus != nullptr)
        {
            bus->DestroyVoice();
            bus = nullptr;
        }
    }
    if (m_master != nullptr)
    {
        m_master->DestroyVoice();
        m_master = nullptr;
    }
    if (m_engine != nullptr)
    {
        if (m_watch != nullptr)
        {
            m_engine->UnregisterForCallbacks(m_watch.get());
        }
        m_engine->Release();
        m_engine = nullptr;
    }
    m_watch.reset();
    if (m_comToUndo)
    {
        CoUninitialize();
        m_comToUndo = false;
    }
}

void Sound::SetVolumes(const Volumes& volumes)
{
    m_volumes = volumes;
    if (!Running())
    {
        return;
    }
    m_master->SetVolume(volumes.master);
    SetAmbience();
    m_buses[static_cast<int>(Bus::Music)]->SetVolume(volumes.music);
    m_buses[static_cast<int>(Bus::Effects)]->SetVolume(volumes.effects);
}

void Sound::UseRecordings(bool on)
{
    if (on == m_recordings)
    {
        return;
    }
    m_recordings = on;
    for (const std::unique_ptr<Voice>& v : m_voices)
    {
        const bool goesOn = v->info.kind == SoundInfo::Kind::Loop || v->info.kind == SoundInfo::Kind::Point;
        if (goesOn && !v->recorded.samples.empty())
        {
            v->source->Stop(0);
            v->source->FlushSourceBuffers();
            v->retry = !SubmitAndStart(*v);
        }
    }
}

void Sound::JumpToMoment(day::Moment moment)
{
    m_fade.Jump(moment);
    BeginTimers(moment);
}

void Sound::ShowMoment(day::Moment moment)
{
    m_fade.Show(moment);
    BeginTimers(moment);
}

void Sound::BeginTimers(day::Moment moment)
{
    for (const std::unique_ptr<Voice>& v : m_voices)
    {
        v->timer.End();
        if (v->info.moment == moment)
        {
            v->timer.Begin(v->info, m_random);
        }
    }
}

void Sound::SetAmbience()
{
    IXAudio2SubmixVoice* bus = m_buses[static_cast<int>(Bus::Ambience)];
    bus->SetVolume(m_volumes.ambience * RoofGain(m_roof) * m_room);
    // XAudio2 takes 2 sin(pi * cutoff / rate) and no more than 1, which is a sixth of the rate: 8000 Hz, and with OneOverQ
    // 1 that lets everything through
    const XAUDIO2_FILTER_PARAMETERS filter{LowPassFilter, XAudio2CutoffFrequencyToRadians(RoofCutoff(m_roof), kRate), 1.0f};
    bus->SetFilterParameters(&filter);
}

void Sound::Step(const std::string& name, int slot, float gain, float pitch)
{
    Voice* v = Find(name);
    if (v == nullptr || v->info.kind != SoundInfo::Kind::Step)
    {
        return;
    }
    if (name != m_ground)
    {
        DL_LOG_INFO("Sound", "the feet: %s", name.c_str()); // the log tells the ground, when that changes
        m_ground = name;
    }
    v->distanceGain = gain;
    v->source->SetVolume(VoiceGain(v->info, m_fade, gain)); // at once: the voice may play before the next Update
    v->source->Stop(0);
    v->source->FlushSourceBuffers();
    v->source->SetFrequencyRatio(pitch);
    SubmitAndStart(*v, slot);
}

void Sound::PlayWhenMore(const std::string& name, int count)
{
    Voice* v = Find(name);
    if (v == nullptr)
    {
        return;
    }
    if (v->count >= 0 && count > v->count)
    {
        Play(name);
    }
    v->count = count;
}

void Sound::Play(const std::string& name)
{
    Voice* v = Find(name);
    if (v == nullptr || v->info.kind == SoundInfo::Kind::Loop)
    {
        return;
    }
    if (v->info.kind != SoundInfo::Kind::Once)
    {
        v->distanceGain = 1.0f;
    }
    v->playing = v->info.kind == SoundInfo::Kind::Point;
    v->source->Stop(0);
    v->source->FlushSourceBuffers();
    if (!SubmitAndStart(*v))
    {
        // a point plays on for a long while (a song, the radio): it is tried again at each Update; a sound played
        // once is a moment's, and late it would be heard out of place
        v->retry = v->info.kind == SoundInfo::Kind::Point;
        DL_LOG_WARN("Sound", "the sound %s could not be played%s", name.c_str(), v->retry ? "; tried again" : "");
        return;
    }
    v->retry = false;
}

void Sound::Silence(const std::string& name)
{
    Voice* v = Find(name);
    if (v != nullptr && v->info.kind == SoundInfo::Kind::Point)
    {
        v->playing = false;
        v->distanceGain = 0.0f;
        v->source->SetVolume(0.0f);
    }
}

bool Sound::Playing(const std::string& name) const
{
    const Voice* v = Find(name);
    return v != nullptr && v->playing;
}

void Sound::SetDistance(const std::string& name, float distance, float inner, float outer, const Bearing& bearing)
{
    Voice* v = Find(name);
    if (v != nullptr)
    {
        v->distanceGain = DistanceGain(distance, inner, outer);
        v->bearing = bearing;
        v->cutoffAsked = PointCutoff(distance, inner, outer, bearing.behind);
    }
}

void Sound::Place(Voice& voice, float seconds)
{
    const float part = 1.0f - std::exp(-seconds / kTurnSeconds); // the same turn at any rate of frames
    voice.ear += (voice.bearing.right - voice.ear) * part;
    voice.cutoff += (voice.cutoffAsked - voice.cutoff) * part;
    // the filter of a source voice runs after its samples are brought to the rate of the bus it feeds
    const XAUDIO2_FILTER_PARAMETERS filter{LowPassFilter, XAudio2CutoffFrequencyToRadians(voice.cutoff, kRate), 1.0f};
    voice.source->SetFilterParameters(&filter);
    if (voice.wave.channels == 1)
    {
        const Ears ears = EarsOf(voice.ear);
        const float matrix[2] = {ears.left, ears.right}; // one channel of the file into the two of the bus
        voice.source->SetOutputMatrix(nullptr, 1, 2, matrix);
    }
}

bool Sound::RetryDue(float seconds)
{
    if (!m_noDevice)
    {
        return false;
    }
    m_silentSeconds += seconds;
    if (m_silentSeconds < kRetrySeconds)
    {
        return false;
    }
    m_silentSeconds = 0.0f;
    return true;
}

bool Sound::Lost() const
{
    return m_watch != nullptr && m_watch->lost;
}

void Sound::Update(float seconds, float fadeSeconds)
{
    if (Lost() && !m_lostLogged)
    {
        DL_LOG_ERROR("Sound", "XAudio2 critical error 0x%08lX: the sound is lost until it starts again",
                     static_cast<unsigned long>(m_watch->error.load()));
        m_lostLogged = true;
    }
    m_fade.Advance(seconds, fadeSeconds);
    const float step = seconds / kRoofSeconds;
    m_roof = m_roofed ? std::min(m_roof + step, 1.0f) : std::max(m_roof - step, 0.0f);
    float lead = 0.0f; // the loudest of the sounds that lead
    for (const std::unique_ptr<Voice>& v : m_voices)
    {
        if (v->retry)
        {
            v->source->FlushSourceBuffers();
            v->retry = !SubmitAndStart(*v);
        }
        if (v->timer.Take(v->info, seconds, m_random))
        {
            Play(v->info.name);
        }
        const float gain = VoiceGain(v->info, m_fade, v->distanceGain);
        v->source->SetVolume(gain);
        if (v->info.kind == SoundInfo::Kind::Point)
        {
            Place(*v, seconds);
            lead = v->info.bus == Bus::Music ? std::max(lead, gain) : lead;
        }
    }
    m_room += (RoomGain(lead) - m_room) * (1.0f - std::exp(-seconds / kRoomSeconds));
    if (Running())
    {
        SetAmbience();
    }
}

std::uint64_t Sound::SamplesPlayed(const std::string& name) const
{
    const Voice* v = Find(name);
    if (v == nullptr)
    {
        return 0;
    }
    XAUDIO2_VOICE_STATE state{};
    v->source->GetState(&state, 0);
    return state.SamplesPlayed;
}

float Sound::Volume(const std::string& name) const
{
    const Voice* v = Find(name);
    if (v == nullptr)
    {
        return 0.0f;
    }
    float volume = 0.0f;
    v->source->GetVolume(&volume);
    return volume;
}

Sound::Voice* Sound::Find(const std::string& name) const
{
    for (const std::unique_ptr<Voice>& v : m_voices)
    {
        if (v->info.name == name)
        {
            return v.get();
        }
    }
    return nullptr;
}

bool Sound::AddLimiter()
{
    XAUDIO2_VOICE_DETAILS details{};
    m_master->GetVoiceDetails(&details);
    FXMASTERINGLIMITER_PARAMETERS limit{FXMASTERINGLIMITER_DEFAULT_RELEASE, FXMASTERINGLIMITER_DEFAULT_LOUDNESS};
    IUnknown* limiter = nullptr;
    if (FAILED(CreateFX(__uuidof(FXMasteringLimiter), &limiter, &limit, sizeof(limit))))
    {
        return false;
    }
    XAUDIO2_EFFECT_DESCRIPTOR effect{limiter, TRUE, details.InputChannels};
    const XAUDIO2_EFFECT_CHAIN chain{1, &effect};
    const bool ok = SUCCEEDED(m_master->SetEffectChain(&chain));
    limiter->Release(); // the chain holds its own reference
    return ok;
}

bool Sound::SubmitAndStart(Voice& voice, int slot)
{
    const Wave& wave = m_recordings && !voice.recorded.samples.empty() ? voice.recorded : voice.wave;
    XAUDIO2_BUFFER buffer{};
    buffer.AudioBytes = static_cast<UINT32>(wave.samples.size() * sizeof(std::int16_t));
    buffer.pAudioData = reinterpret_cast<const BYTE*>(wave.samples.data());
    buffer.Flags = XAUDIO2_END_OF_STREAM;
    if (voice.info.kind == SoundInfo::Kind::Loop || voice.info.kind == SoundInfo::Kind::Point)
    {
        buffer.LoopCount = XAUDIO2_LOOP_INFINITE;
    }
    if (voice.info.kind == SoundInfo::Kind::Step && !voice.info.file.empty())
    {
        const std::size_t frames = wave.samples.size() / static_cast<std::size_t>(wave.channels);
        buffer.PlayLength = static_cast<UINT32>(frames / kStepsInFile);
        buffer.PlayBegin = buffer.PlayLength * static_cast<UINT32>(slot);
    }
    return SUCCEEDED(voice.source->SubmitSourceBuffer(&buffer)) && SUCCEEDED(voice.source->Start(0));
}

int RunSoundTest(const Config& config)
{
    SoundList list;
    std::string error;
    Sound sound;
    if (!list.Load("data/sounds.tsv", error) || !sound.Start(list, "data/sounds", error, true, "data/recorded"))
    {
        DL_LOG_ERROR("Sound", "sound test: %s", error.c_str());
        return 1;
    }
    Volumes volumes = ReadVolumes(config);
    volumes.master = 0.0f; // silent: the graph runs all the same
    const float crossfade = ReadCrossfadeSeconds(config);
    sound.SetVolumes(volumes);
    sound.JumpToMoment(day::Moment::Noon);
    // the samples each voice played while its own volume was above 0: a voice that runs silent counts for nothing
    std::vector<std::uint64_t> heard(list.Sounds().size(), 0);
    std::vector<std::uint64_t> last(list.Sounds().size(), 0);
    // 1.5 s in steps of 20 ms, half a second in each moment (noon, evening, night), the ambience crossfaded into it;
    // at the start of each, every sound is played again (a sound played once is heard only in its moment), beside
    // the listener
    const day::Moment moments[] = {day::Moment::Noon, day::Moment::Evening, day::Moment::Night};
    for (int step = 0; step < 75; ++step)
    {
        if (step % 25 == 0)
        {
            sound.UseRecordings(step == 25); // changed while everything plays, and back
            sound.ShowMoment(moments[step / 25]);
            for (const SoundInfo& s : list.Sounds())
            {
                sound.Play(s.name);
                sound.SetDistance(s.name, 0.0f, kTestInner, kTestOuter);
            }
        }
        sound.Update(0.02f, crossfade);
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
        for (std::size_t i = 0; i < heard.size(); ++i)
        {
            const std::string& name = list.Sounds()[i].name;
            const std::uint64_t now = sound.SamplesPlayed(name);
            // a voice started again counts from 0, so only a rise is added
            if (now > last[i] && sound.Volume(name) > 0.0f)
            {
                heard[i] += now - last[i];
            }
            last[i] = now;
        }
    }
    int silent = 0;
    int voices = 0;
    for (std::size_t i = 0; i < heard.size(); ++i)
    {
        ++voices;
        if (heard[i] == 0)
        {
            DL_LOG_ERROR("Sound", "sound test: %s played nothing at a volume above 0", list.Sounds()[i].name.c_str());
            ++silent;
        }
    }
    DL_LOG_INFO("Sound", "sound test: %d of %d voices played at a volume above 0 (master at 0)", voices - silent,
                voices);
    if (sound.Lost())
    {
        DL_LOG_ERROR("Sound", "sound test: the engine was lost on the way (a critical error of XAudio2)");
    }
    return SoundTestCode(silent, sound.Lost());
}

} // namespace dl::sound
