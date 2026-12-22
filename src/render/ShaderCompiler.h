// ShaderCompiler.h - the bytecode of one entry point of an HLSL file at run time, with the flags of the project: read
//                    from the cache of compiled shaders, or compiled and put there (render/ShaderCache.h).
// Flags:     row-major matrices (docs/CONVENTIONS.md, "HLSL") and strict mode; Debug adds debug information and turns
//            the optimiser off, Release optimises at level 3.
// Path:      relative to the working directory (the project folder under the debugger; the folder of the exe
//            otherwise, because the post-build step copies shaders\ next to it), as is the cache, build/shadercache.
// Errors:    the compiler's message (or the reason the file could not be read) is logged under `logModule`; the
//            function then returns false and `out` stays empty. A shader with an error is never kept.
// Warnings:  logged each time, also from the cache, which keeps them beside the bytecode: tools/check.ps1 reads them in
//            the log whether the shader was compiled in that run or before.
// Threading: main thread only (it logs).
#pragma once

#include <d3dcommon.h>
#include <wrl/client.h>

namespace dl
{

bool CompileShader(const char* path, const char* entry, const char* target, Microsoft::WRL::ComPtr<ID3DBlob>& out,
                   const char* logModule = "Shader");

/// One line in the log for the shaders asked for since the last call: how many came from the cache, how many were
/// compiled, and the time of both.
void LogShaderCache();

} // namespace dl
