// Optional entry point for WpfProof.cs on Windows 11 with .NET Framework.
// Record the target, installed runtime and process separately, including on Arm.
using System;
using System.Diagnostics;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.Versioning;
using Microsoft.Win32;

[assembly: TargetFramework(".NETFramework,Version=v4.8")]

internal static class FrameworkProof
{
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool IsWow64Process2(IntPtr process, out ushort machine, out ushort nativeMachine);

    [STAThread]
    static int Main(string[] args)
    {
        if (args.Length != 3)
        {
            Console.Error.WriteLine("Usage: FrameworkProof FAMILY FONT_ROOT OUTPUT_DIRECTORY");
            return 2;
        }
        try
        {
            var executable = Assembly.GetExecutingAssembly();
            var target = (TargetFrameworkAttribute)Attribute.GetCustomAttribute(
                executable, typeof(TargetFrameworkAttribute));
            var key = @"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full";
            int release = Convert.ToInt32(Registry.GetValue(key, "Release", 0));
            Console.WriteLine("Target={0} Installed={1} Release={2} CLR={3}",
                target.FrameworkName, Registry.GetValue(key, "Version", ""), release, Environment.Version);
            Console.WriteLine("PresentationCore={0}", FileVersionInfo.GetVersionInfo(
                typeof(System.Windows.Media.GlyphRun).Assembly.Location).FileVersion);
            using (var self = Process.GetCurrentProcess())
            {
                ushort machine, nativeMachine;
                if (!IsWow64Process2(self.Handle, out machine, out nativeMachine))
                    throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
                Console.WriteLine("OSMachine=0x{0:X4} ProcessMachine=0x{1:X4} Environment={2} PE={3} Bits={4} Session={5}",
                    nativeMachine, machine, Environment.GetEnvironmentVariable("PROCESSOR_ARCHITECTURE"),
                    executable.GetName().ProcessorArchitecture, IntPtr.Size * 8, self.SessionId);
            }
            if (release < 528040 || IntPtr.Size != 8)
                throw new InvalidOperationException("Expected a 64-bit process on .NET Framework 4.8 or later.");
            return SoraBurmeseProof.Run(args[0], args[1], args[2]);
        }
        catch (Exception error)
        {
            Console.Error.WriteLine(error);
            return 2;
        }
    }
}
