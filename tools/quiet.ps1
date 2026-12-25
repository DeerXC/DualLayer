# quiet.ps1 - dot-sourced by the scripts that start programs nobody watches: a program that crashes or misses a DLL ends with its exit
# code, and Windows brings up no box that waits for OK. The error mode is a property of the process that its children take over; the tools
# in Python set it in tools/running.py. It holds until this PowerShell is closed.
if (-not ("DualLayer.Quiet" -as [type]))
{
    Add-Type -Namespace DualLayer -Name Quiet -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetErrorMode(uint mode);'
}
[void][DualLayer.Quiet]::SetErrorMode(0x0001 -bor 0x0002) # SEM_FAILCRITICALERRORS, SEM_NOGPFAULTERRORBOX
