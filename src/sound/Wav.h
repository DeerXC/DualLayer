// Wav.h - a sound file read (docs/DESIGN.md 10.8): a WAV of 16-bit PCM, mono or stereo, at any rate, the one form the
// game's sounds are kept in; the PCM may be written plain (format 1) or as WAVE_FORMAT_EXTENSIBLE (format 0xFFFE,
// which many editors write) whose subformat is PCM. The file is a RIFF list of chunks; "fmt " says the form and
// "data" holds the samples, and any other chunk (a "LIST" of names, a "cue ") is stepped over. Anything else (8 or 24
// bits, floats, compressed) is refused by name, so a file saved wrongly is found when it is read, before it can
// play as noise.
// Plain C++, no Windows: tested without a sound device (tests/test_sound.cpp).
// Layout: little-endian; a chunk is its four-letter id, its size (u32) and that many bytes, then one byte of padding
//         when the size is odd.
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <string>
#include <utility>
#include <vector>

namespace dl::sound
{

/// The samples of a sound: 16 bits each, the channels interleaved (left, right, left, ...).
struct Wave
{
    int channels = 1;
    int rate = 48000;                  ///< samples a second, per channel
    std::vector<std::int16_t> samples; ///< frames * channels
};

namespace detail
{
inline std::uint32_t U32(const std::uint8_t* p)
{
    return static_cast<std::uint32_t>(p[0]) | static_cast<std::uint32_t>(p[1]) << 8 |
           static_cast<std::uint32_t>(p[2]) << 16 | static_cast<std::uint32_t>(p[3]) << 24;
}
inline std::uint16_t U16(const std::uint8_t* p)
{
    return static_cast<std::uint16_t>(p[0] | p[1] << 8);
}

/// Whether the fmt chunk at `fmt`, `size` bytes, is WAVE_FORMAT_EXTENSIBLE with the PCM subformat: format 0xFFFE, at
/// least 40 bytes, and at byte 24 the GUID 00000001-0000-0010-8000-00AA00389B71 as the file stores it.
inline bool ExtensiblePcm(const std::uint8_t* fmt, std::uint32_t size)
{
    static const std::uint8_t kPcm[16] = {0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x10, 0x00,
                                          0x80, 0x00, 0x00, 0xAA, 0x00, 0x38, 0x9B, 0x71};
    return U16(fmt) == 0xFFFE && size >= 40 && std::memcmp(fmt + 24, kPcm, 16) == 0;
}
} // namespace detail

/// The WAV in `bytes` into `out`; false, with `error` said and `out` as it was, for anything that is not 16-bit PCM
/// with one or two channels.
inline bool ParseWav(const std::vector<std::uint8_t>& bytes, Wave& out, std::string& error)
{
    const std::uint8_t* b = bytes.data();
    const std::size_t size = bytes.size();
    if (size < 12 || std::memcmp(b, "RIFF", 4) != 0 || std::memcmp(b + 8, "WAVE", 4) != 0)
    {
        error = "not a WAV (RIFF ... WAVE)";
        return false;
    }
    Wave wave;
    bool haveFormat = false;
    for (std::size_t at = 12; at + 8 <= size;)
    {
        const std::uint32_t chunk = detail::U32(b + at + 4);
        const std::size_t body = at + 8;
        if (chunk > size - body)
        {
            error = "a chunk runs past the end of the file";
            return false;
        }
        if (std::memcmp(b + at, "fmt ", 4) == 0)
        {
            if (chunk < 16)
            {
                error = "the fmt chunk is too short";
                return false;
            }
            const std::uint16_t format = detail::U16(b + body);
            wave.channels = detail::U16(b + body + 2);
            wave.rate = static_cast<int>(detail::U32(b + body + 4));
            const std::uint16_t bits = detail::U16(b + body + 14);
            if (format != 1 && !detail::ExtensiblePcm(b + body, chunk))
            {
                error = "not PCM (format " + std::to_string(format) + ")";
                return false;
            }
            if (bits != 16)
            {
                error = "not 16-bit PCM (format " + std::to_string(format) + ", " + std::to_string(bits) + " bits)";
                return false;
            }
            if (wave.channels < 1 || wave.channels > 2 || wave.rate <= 0)
            {
                error = "one or two channels at a rate above 0 are read";
                return false;
            }
            haveFormat = true;
        }
        else if (std::memcmp(b + at, "data", 4) == 0)
        {
            if (!haveFormat)
            {
                error = "the data comes before the fmt chunk";
                return false;
            }
            wave.samples.resize(chunk / 2);
            for (std::size_t i = 0; i < wave.samples.size(); ++i)
            {
                wave.samples[i] = static_cast<std::int16_t>(detail::U16(b + body + 2 * i));
            }
            if (wave.samples.empty())
            {
                error = "the data holds no samples";
                return false;
            }
            if (wave.samples.size() % static_cast<std::size_t>(wave.channels) != 0)
            {
                error = "the data is not a whole number of frames";
                return false;
            }
            out = std::move(wave);
            return true;
        }
        at = body + chunk + (chunk & 1u);
    }
    error = haveFormat ? "no data chunk" : "no fmt chunk";
    return false;
}

/// ParseWav of the file at `path`, a UTF-8 name. WHY through a u8string: a narrow string is read in the ANSI code
/// page, so a file named in kanji (data/sounds.tsv is UTF-8) would not be found.
inline bool LoadWav(const std::string& path, Wave& out, std::string& error)
{
    std::ifstream file(std::filesystem::path(std::u8string(path.begin(), path.end())), std::ios::binary);
    if (!file)
    {
        error = "cannot open " + path;
        return false;
    }
    const std::vector<std::uint8_t> bytes((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    if (!ParseWav(bytes, out, error))
    {
        error = path + ": " + error;
        return false;
    }
    return true;
}

} // namespace dl::sound
