// ShaderCache.h - compiled shaders kept on disk between runs, each found by a hash of everything that decides it.
// Key:      CacheKey hashes the text of the shader and of every file it includes, the entry point, the target, the
//           flags and the version of the compiler. An edit of any of them gives another key, so an old entry is never
//           asked for again: there is no date to compare and nothing to invalidate. The project passes no macros to the
//           compiler; a #define is part of the text.
// Sources:  ReadSources finds the includes by reading the text for #include lines, also those inside an #if that is off
//           (one file too many only costs a needless compile). ShaderCompiler.cpp gives the compiler these texts and no
//           others: what is compiled is what was hashed, also when a file is saved in between.
// Entry:    FOLDER/KEY.shader: a mark with the version of the format, the key, a checksum, the warnings of the compiler
//           and the bytecode. An entry that is cut short or damaged is a miss.
// Plain C++ without Windows or Direct3D (tests/test_shadercache.cpp).
#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace dl::shadercache
{

/// One file of a shader: its path as it is opened (relative to the working directory, '/' between the parts).
struct Source
{
    std::string path;
    std::string text;
};

/// What is asked of the compiler, beside the sources.
struct Request
{
    std::string entry;
    std::string target;
    std::uint32_t flags = 0;
    std::string compiler; ///< the version of the compiler
};

struct Entry
{
    std::vector<unsigned char> bytecode;
    std::string warnings; ///< what the compiler said of a shader that compiled; said again at every hit
};

/// The path of a file that `from` includes as "name": beside `from`.
std::string IncludedPath(const std::string& from, const std::string& name);

/// The file at `path` first, then every file it includes, directly or through another, each once. False when `path`
/// cannot be read. An included file that cannot be read is left out: the compiler says so if it needs it.
bool ReadSources(const std::string& path, std::vector<Source>& out);

std::uint64_t CacheKey(const std::vector<Source>& sources, const Request& request);

/// The bytes of an entry's file, and back. Unpack is false when they are not a whole entry of this key.
std::vector<unsigned char> Pack(std::uint64_t key, const Entry& entry);
bool Unpack(const std::vector<unsigned char>& bytes, std::uint64_t key, Entry& out);

/// False: a miss (no such entry, or one that cannot be used).
bool Load(const std::string& folder, std::uint64_t key, Entry& out);

/// Writes the entry under a name of `writer`'s own (the process id), then renames it: another game never reads half a
/// file. False when the folder cannot be written; the game then compiles again at the next start.
bool Store(const std::string& folder, std::uint64_t key, const Entry& entry, std::uint32_t writer);

/// When the folder's files are over `maxBytes` together, deletes the oldest until they are under half of it.
void Trim(const std::string& folder, std::uint64_t maxBytes);

} // namespace dl::shadercache
