#include "render/ShaderCompiler.h"

#include "core/Log.h"
#include "render/ShaderCache.h"

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <d3dcompiler.h>

#include <chrono>
#include <cstring>
#include <string>
#include <vector>

namespace dl
{

namespace
{

constexpr char kCacheFolder[] = "build/shadercache";
constexpr std::uint64_t kCacheMaxBytes = 64ull * 1024 * 1024; // UNITS: bytes

/// Since the last LogShaderCache.
struct Counts
{
    int hits = 0;
    int misses = 0;
    double seconds = 0.0;
};
Counts g_counts;

/// The file version of the loaded d3dcompiler DLL, such as "10.0.26100.1"; empty when Windows does not say. WHY not
/// D3D_COMPILER_VERSION: the header's 47 stays while an update of Windows replaces the DLL.
std::string CompilerVersion()
{
    wchar_t path[MAX_PATH];
    const DWORD length = GetModuleFileNameW(GetModuleHandleW(D3DCOMPILER_DLL_W), path, MAX_PATH);
    if (length == 0 || length == MAX_PATH)
    {
        return {};
    }
    std::vector<unsigned char> info(GetFileVersionInfoSizeW(path, nullptr));
    void* found = nullptr;
    UINT size = 0;
    if (info.empty() || !GetFileVersionInfoW(path, 0, static_cast<DWORD>(info.size()), info.data()) ||
        !VerQueryValueW(info.data(), L"\\", &found, &size) || size < sizeof(VS_FIXEDFILEINFO))
    {
        return {};
    }
    const auto* fixed = static_cast<const VS_FIXEDFILEINFO*>(found);
    return std::to_string(HIWORD(fixed->dwFileVersionMS)) + "." + std::to_string(LOWORD(fixed->dwFileVersionMS)) + "." +
           std::to_string(HIWORD(fixed->dwFileVersionLS)) + "." + std::to_string(LOWORD(fixed->dwFileVersionLS));
}

/// Gives the compiler the included files from the texts that were hashed.
class Includes : public ID3DInclude
{
public:
    explicit Includes(const std::vector<shadercache::Source>& sources) : m_sources(sources) {}

    HRESULT __stdcall Open(D3D_INCLUDE_TYPE, LPCSTR name, LPCVOID parent, LPCVOID* data, UINT* bytes) override
    {
        // `parent` is the text of the including file as given here, or null for the shader itself
        const shadercache::Source* from = &m_sources.front();
        for (const shadercache::Source& source : m_sources)
        {
            from = source.text.data() == parent ? &source : from;
        }
        const std::string path = shadercache::IncludedPath(from->path, name);
        for (const shadercache::Source& source : m_sources)
        {
            if (source.path == path)
            {
                *data = source.text.data();
                *bytes = static_cast<UINT>(source.text.size());
                return S_OK;
            }
        }
        return E_FAIL; // the compiler reports the file as one it cannot open
    }

    HRESULT __stdcall Close(LPCVOID) override { return S_OK; } // the texts are the caller's

private:
    const std::vector<shadercache::Source>& m_sources;
};

/// The sources compiled into `out`; false when they do not compile (the log says why).
bool Compile(const std::vector<shadercache::Source>& sources, const shadercache::Request& request,
             shadercache::Entry& out, const char* logModule)
{
    const shadercache::Source& shader = sources.front();
    Includes includes(sources);
    Microsoft::WRL::ComPtr<ID3DBlob> code;
    Microsoft::WRL::ComPtr<ID3DBlob> messages; // errors, or the warnings of a shader that compiles
    const HRESULT hr =
        D3DCompile(shader.text.data(), shader.text.size(), shader.path.c_str(), nullptr, &includes, request.entry.c_str(),
                   request.target.c_str(), request.flags, 0, &code, &messages);
    const char* said = messages != nullptr ? static_cast<const char*>(messages->GetBufferPointer()) : "";
    if (FAILED(hr))
    {
        DL_LOG_ERROR(logModule, "shader %s (%s) in %s failed (0x%08X):\n%s", request.entry.c_str(),
                     request.target.c_str(), shader.path.c_str(), static_cast<unsigned>(hr), said);
        return false;
    }
    const auto* bytes = static_cast<const unsigned char*>(code->GetBufferPointer());
    out.bytecode.assign(bytes, bytes + code->GetBufferSize());
    out.warnings = said;
    return true;
}

} // namespace

bool CompileShader(const char* path, const char* entry, const char* target, Microsoft::WRL::ComPtr<ID3DBlob>& out,
                   const char* logModule)
{
    out.Reset();
    const auto start = std::chrono::steady_clock::now();
    static const std::string compiler = CompilerVersion();
    shadercache::Request request{entry, target, 0, compiler};
    request.flags =
        D3DCOMPILE_PACK_MATRIX_ROW_MAJOR | D3DCOMPILE_ENABLE_STRICTNESS; // docs/CONVENTIONS.md, as common.hlsli
#if defined(_DEBUG)
    request.flags |= D3DCOMPILE_DEBUG | D3DCOMPILE_SKIP_OPTIMIZATION;
#else
    request.flags |= D3DCOMPILE_OPTIMIZATION_LEVEL3;
#endif
    std::vector<shadercache::Source> sources;
    if (!shadercache::ReadSources(path, sources))
    {
        DL_LOG_ERROR(logModule, "cannot read %s: is the working directory the project folder?", path);
        return false;
    }
    const std::uint64_t key = shadercache::CacheKey(sources, request);
    shadercache::Entry compiled;
    const bool useCache = !compiler.empty(); // a compiler of unknown version: nothing tells its bytecode from another's
    const bool hit = useCache && shadercache::Load(kCacheFolder, key, compiled);
    if (!hit)
    {
        if (!Compile(sources, request, compiled, logModule))
        {
            return false;
        }
        if (useCache && shadercache::Store(kCacheFolder, key, compiled, GetCurrentProcessId()))
        {
            shadercache::Trim(kCacheFolder, kCacheMaxBytes);
        }
    }
    if (!compiled.warnings.empty())
    {
        DL_LOG_WARN(logModule, "shader %s (%s) in %s:\n%s", entry, target, path, compiled.warnings.c_str());
    }
    if (FAILED(D3DCreateBlob(compiled.bytecode.size(), &out)))
    {
        DL_LOG_ERROR(logModule, "no memory for the shader %s of %s", entry, path);
        return false;
    }
    std::memcpy(out->GetBufferPointer(), compiled.bytecode.data(), compiled.bytecode.size());
    ++(hit ? g_counts.hits : g_counts.misses);
    g_counts.seconds += std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
    return true;
}

void LogShaderCache()
{
    DL_LOG_INFO("Shader", "%d shaders from the cache, %d compiled, in %.2f s", g_counts.hits, g_counts.misses,
                g_counts.seconds);
    g_counts = Counts{};
}

} // namespace dl
