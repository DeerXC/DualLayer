// CrashReport.h - what a crash leaves behind: a stack in the log and a minidump beside it.
// Owns:      nothing; it sets the unhandled-exception filter of the process.
// Threading: a crash on any thread is reported by that thread (a driver keeps threads of its own); the log is the main
//            thread's, so a line may be mixed into one it was writing. The process ends right after.
#pragma once

namespace dl::crash
{
/// From now on an unhandled exception writes its code, address, registers and stack into the log, and a minidump to
/// logs/crash_PID.dmp (Visual Studio opens it). Windows then ends the program and records it as before.
void Install();
} // namespace dl::crash
