#include "render/ShaderCache.h"

#include <algorithm>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <system_error>

namespace dl::shadercache
{

namespace
{

namespace fs = std::filesystem;

// "DLSH", then the version of the format: another version reads as a damaged entry
constexpr char kMark[8] = {'D', 'L', 'S', 'H', '0', '0', '0', '1'};

// The bytes before the warnings: the mark, the key, the checksum, then the sizes of the warnings and of the bytecode.
constexpr std::size_t kHeaderBytes = sizeof(kMark) + 2 * sizeof(std::uint64_t) + 2 * sizeof(std::uint32_t);

// FNV-1a, 64 bits: each byte is mixed in by an XOR and a multiplication by a prime. WHY no stronger hash: nobody forges
// a shader here, and with a few hundred entries the chance of two keys meeting by accident is about 1 in 10^14.
constexpr std::uint64_t kHashStart = 14695981039346656037ull;

std::uint64_t Mix(std::uint64_t hash, const void* data, std::size_t size)
{
    const auto* bytes = static_cast<const unsigned char*>(data);
    for (std::size_t i = 0; i < size; ++i)
    {
        hash = (hash ^ bytes[i]) * 1099511628211ull;
    }
    return hash;
}

// WHY the length first: without it "ab" + "c" and "a" + "bc" would hash alike
std::uint64_t MixText(std::uint64_t hash, const std::string& text)
{
    const std::uint64_t size = text.size();
    return Mix(Mix(hash, &size, sizeof(size)), text.data(), text.size());
}

/// The whole file into `out`, a string or a vector of bytes.
template <typename Bytes>
bool ReadBytes(const fs::path& path, Bytes& out)
{
    std::ifstream file(path, std::ios::binary | std::ios::ate); // opened at its end: the place there is its size
    if (!file)
    {
        return false;
    }
    out.resize(static_cast<std::size_t>(file.tellg()));
    file.seekg(0);
    file.read(reinterpret_cast<char*>(out.data()), static_cast<std::streamsize>(out.size()));
    return file.good();
}

/// The name of an #include line, empty for any other line.
std::string IncludeOf(const std::string& line)
{
    const char* blank = " \t";
    std::size_t at = line.find_first_not_of(blank);
    if (at == std::string::npos || line[at] != '#')
    {
        return {};
    }
    at = line.find_first_not_of(blank, at + 1);
    if (at == std::string::npos || line.compare(at, 7, "include") != 0)
    {
        return {};
    }
    const std::size_t open = line.find_first_of("\"<", at + 7);
    const std::size_t close = open == std::string::npos ? open : line.find_first_of("\">", open + 1);
    return close == std::string::npos ? std::string() : line.substr(open + 1, close - open - 1);
}

fs::path EntryPath(const std::string& folder, std::uint64_t key)
{
    char name[32];
    std::snprintf(name, sizeof(name), "%016llx.shader", static_cast<unsigned long long>(key));
    return fs::path(folder) / name;
}

} // namespace

std::string IncludedPath(const std::string& from, const std::string& name)
{
    return (fs::path(from).parent_path() / name).lexically_normal().generic_string();
}

bool ReadSources(const std::string& path, std::vector<Source>& out)
{
    out.assign(1, Source{path, {}});
    if (!ReadBytes(path, out[0].text))
    {
        out.clear();
        return false;
    }
    for (std::size_t k = 0; k < out.size(); ++k) // the list grows while it is walked, until no file names a new one
    {
        const std::string from = out[k].path;
        const std::string text = out[k].text; // WHY a copy: push_back below moves the list
        std::size_t start = 0;
        while (start < text.size())
        {
            const std::size_t end = std::min(text.find('\n', start), text.size());
            const std::string name = IncludeOf(text.substr(start, end - start));
            start = end + 1;
            if (name.empty())
            {
                continue;
            }
            Source found{IncludedPath(from, name), {}};
            const bool known =
                std::any_of(out.begin(), out.end(), [&](const Source& s) { return s.path == found.path; });
            if (!known && ReadBytes(found.path, found.text))
            {
                out.push_back(std::move(found));
            }
        }
    }
    return true;
}

std::uint64_t CacheKey(const std::vector<Source>& sources, const Request& request)
{
    std::uint64_t hash = kHashStart;
    for (const Source& source : sources)
    {
        hash = MixText(MixText(hash, source.path), source.text);
    }
    hash = MixText(MixText(MixText(hash, request.entry), request.target), request.compiler);
    return Mix(hash, &request.flags, sizeof(request.flags));
}

std::vector<unsigned char> Pack(std::uint64_t key, const Entry& entry)
{
    const std::uint32_t sizes[2] = {static_cast<std::uint32_t>(entry.warnings.size()),
                                    static_cast<std::uint32_t>(entry.bytecode.size())};
    std::uint64_t checksum = Mix(kHashStart, sizes, sizeof(sizes));
    checksum = Mix(checksum, entry.warnings.data(), entry.warnings.size());
    checksum = Mix(checksum, entry.bytecode.data(), entry.bytecode.size());

    std::vector<unsigned char> bytes;
    bytes.reserve(kHeaderBytes + entry.warnings.size() + entry.bytecode.size());
    const auto add = [&bytes](const void* data, std::size_t size)
    {
        const auto* from = static_cast<const unsigned char*>(data);
        bytes.insert(bytes.end(), from, from + size);
    };
    add(kMark, sizeof(kMark));
    add(&key, sizeof(key));
    add(&checksum, sizeof(checksum));
    add(sizes, sizeof(sizes));
    add(entry.warnings.data(), entry.warnings.size());
    add(entry.bytecode.data(), entry.bytecode.size());
    return bytes;
}

bool Unpack(const std::vector<unsigned char>& bytes, std::uint64_t key, Entry& out)
{
    if (bytes.size() < kHeaderBytes || std::memcmp(bytes.data(), kMark, sizeof(kMark)) != 0)
    {
        return false;
    }
    std::uint64_t kept[2] = {}; // the key and the checksum
    std::uint32_t sizes[2] = {}; // the warnings and the bytecode
    std::memcpy(kept, bytes.data() + sizeof(kMark), sizeof(kept));
    std::memcpy(sizes, bytes.data() + sizeof(kMark) + sizeof(kept), sizeof(sizes));
    const std::size_t hashedFrom = kHeaderBytes - sizeof(sizes);
    if (kept[0] != key || bytes.size() - kHeaderBytes != std::uint64_t{sizes[0]} + sizes[1] ||
        kept[1] != Mix(kHashStart, bytes.data() + hashedFrom, bytes.size() - hashedFrom))
    {
        return false;
    }
    const unsigned char* warnings = bytes.data() + kHeaderBytes;
    const unsigned char* bytecode = warnings + sizes[0];
    out.warnings.assign(warnings, bytecode);
    out.bytecode.assign(bytecode, bytecode + sizes[1]);
    return true;
}

bool Load(const std::string& folder, std::uint64_t key, Entry& out)
{
    std::vector<unsigned char> bytes;
    return ReadBytes(EntryPath(folder, key), bytes) && Unpack(bytes, key, out);
}

bool Store(const std::string& folder, std::uint64_t key, const Entry& entry, std::uint32_t writer)
{
    std::error_code error;
    fs::create_directories(folder, error);
    const fs::path path = EntryPath(folder, key);
    fs::path own = path;
    own += "." + std::to_string(writer);
    const std::vector<unsigned char> bytes = Pack(key, entry);
    bool written = false;
    {
        std::ofstream file(own, std::ios::binary | std::ios::trunc);
        file.write(reinterpret_cast<const char*>(bytes.data()), static_cast<std::streamsize>(bytes.size()));
        file.close(); // WHY by hand: a full disk may show only here
        written = file.good();
    }
    if (written)
    {
        fs::rename(own, path, error); // takes the place of an entry of the same name
    }
    if (!written || error)
    {
        std::error_code ignored;
        fs::remove(own, ignored);
        return false;
    }
    return true;
}

void Trim(const std::string& folder, std::uint64_t maxBytes)
{
    struct File
    {
        fs::path path;
        fs::file_time_type time;
        std::uint64_t size = 0;
    };
    std::vector<File> files;
    std::uint64_t total = 0;
    std::error_code error;
    for (fs::directory_iterator it(folder, error), end; !error && it != end; it.increment(error))
    {
        std::error_code gone; // another game may delete a file while this one looks
        const std::uint64_t size = it->file_size(gone);
        const fs::file_time_type time = gone ? fs::file_time_type{} : it->last_write_time(gone);
        if (!gone)
        {
            files.push_back({it->path(), time, size});
            total += size;
        }
    }
    if (total <= maxBytes)
    {
        return;
    }
    std::sort(files.begin(), files.end(), [](const File& a, const File& b) { return a.time < b.time; });
    for (const File& file : files)
    {
        if (total <= maxBytes / 2)
        {
            return;
        }
        std::error_code ignored;
        fs::remove(file.path, ignored);
        total -= file.size;
    }
}

} // namespace dl::shadercache
