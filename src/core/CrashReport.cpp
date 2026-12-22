#include "core/CrashReport.h"

#include "core/Log.h"

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <dbghelp.h>

#include <cstdio>
#include <cstring>

namespace dl::crash
{
namespace
{
constexpr int kMaxFrames = 48;

/// One address as "module+0xOFFSET  function+0xOFFSET line N". A module without a .pdb (a driver) gives the nearest
/// function it exports, often far away: its own offset is then what two crashes are compared by.
void LogAddress(HANDLE process, DWORD64 address)
{
    char path[MAX_PATH] = "?";
    const DWORD64 base = SymGetModuleBase64(process, address);
    if (base != 0)
    {
        GetModuleFileNameA(reinterpret_cast<HMODULE>(base), path, MAX_PATH);
    }
    const char* slash = std::strrchr(path, '\\');

    alignas(SYMBOL_INFO) char room[sizeof(SYMBOL_INFO) + 256] = {}; // the name is written behind the struct
    auto* symbol = reinterpret_cast<SYMBOL_INFO*>(room);
    symbol->SizeOfStruct = sizeof(SYMBOL_INFO);
    symbol->MaxNameLen = 255;
    DWORD64 into = 0;
    const bool named = SymFromAddr(process, address, &into, symbol) != FALSE;
    IMAGEHLP_LINE64 line{};
    line.SizeOfStruct = sizeof(line);
    DWORD column = 0;
    const bool lined = SymGetLineFromAddr64(process, address, &column, &line) != FALSE;
    char place[32] = "";
    if (lined)
    {
        std::snprintf(place, sizeof(place), " line %lu", line.LineNumber);
    }
    DL_LOG_ERROR("Crash", "  at %s+0x%llx  %s+0x%llx%s", slash != nullptr ? slash + 1 : path, address - base,
                 named ? symbol->Name : "?", into, place);
}

/// The calls that led to the crash, the innermost first.
void LogStack(HANDLE process, CONTEXT context) // a copy: the walk changes it
{
    STACKFRAME64 frame{};
    frame.AddrPC.Offset = context.Rip;
    frame.AddrFrame.Offset = context.Rbp;
    frame.AddrStack.Offset = context.Rsp;
    frame.AddrPC.Mode = frame.AddrFrame.Mode = frame.AddrStack.Mode = AddrModeFlat;
    for (int i = 0; i < kMaxFrames; ++i)
    {
        if (StackWalk64(IMAGE_FILE_MACHINE_AMD64, process, GetCurrentThread(), &frame, &context, nullptr,
                        SymFunctionTableAccess64, SymGetModuleBase64, nullptr) == FALSE ||
            frame.AddrPC.Offset == 0)
        {
            break;
        }
        LogAddress(process, frame.AddrPC.Offset);
    }
}

void WriteDump(HANDLE process, EXCEPTION_POINTERS* exception)
{
    char path[64];
    std::snprintf(path, sizeof(path), "logs/crash_%lu.dmp", GetCurrentProcessId());
    const HANDLE file = CreateFileA(path, GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (file == INVALID_HANDLE_VALUE)
    {
        DL_LOG_ERROR("Crash", "%s cannot be written", path);
        return;
    }
    MINIDUMP_EXCEPTION_INFORMATION info{GetCurrentThreadId(), exception, FALSE};
    // the stacks of every thread and the memory they point to: a few MB, against the whole memory of the game
    const auto kind = static_cast<MINIDUMP_TYPE>(MiniDumpWithIndirectlyReferencedMemory | MiniDumpWithThreadInfo |
                                                 MiniDumpWithUnloadedModules);
    const BOOL written = MiniDumpWriteDump(process, GetCurrentProcessId(), file, kind, &info, nullptr, nullptr);
    CloseHandle(file);
    DL_LOG_ERROR("Crash", "%s %s", path, written != FALSE ? "written" : "is not complete");
}

LONG WINAPI Report(EXCEPTION_POINTERS* exception)
{
    static volatile LONG reporting = 0;
    if (InterlockedExchange(&reporting, 1) != 0)
    {
        return EXCEPTION_CONTINUE_SEARCH; // a second thread, or a crash inside this report
    }
    const EXCEPTION_RECORD& record = *exception->ExceptionRecord;
    const CONTEXT& c = *exception->ContextRecord;
    const bool access = record.ExceptionCode == EXCEPTION_ACCESS_VIOLATION && record.NumberParameters >= 2;
    DL_LOG_ERROR("Crash", "exception 0x%08lX on thread %lu", record.ExceptionCode, GetCurrentThreadId());
    if (access)
    {
        const ULONG_PTR how = record.ExceptionInformation[0]; // 0 read, 1 write, 8 execute
        DL_LOG_ERROR("Crash", "%s of address 0x%llx", how == 0 ? "read" : how == 1 ? "write" : "execute",
                     static_cast<unsigned long long>(record.ExceptionInformation[1]));
    }
    DL_LOG_ERROR("Crash", "rax %llx rbx %llx rcx %llx rdx %llx rsi %llx rdi %llx", c.Rax, c.Rbx, c.Rcx, c.Rdx, c.Rsi, c.Rdi);
    DL_LOG_ERROR("Crash", "r8 %llx r9 %llx r10 %llx r11 %llx r12 %llx r13 %llx r14 %llx r15 %llx", c.R8, c.R9, c.R10,
                 c.R11, c.R12, c.R13, c.R14, c.R15);
    const HANDLE process = GetCurrentProcess();
    SymSetOptions(SYMOPT_UNDNAME | SYMOPT_DEFERRED_LOADS | SYMOPT_LOAD_LINES | SYMOPT_FAIL_CRITICAL_ERRORS);
    SymInitialize(process, nullptr, TRUE);
    LogStack(process, c);
    WriteDump(process, exception);
    return EXCEPTION_CONTINUE_SEARCH; // Windows ends the program and keeps its own record (the event log)
}
} // namespace

void Install()
{
    SetUnhandledExceptionFilter(&Report);
}
} // namespace dl::crash
