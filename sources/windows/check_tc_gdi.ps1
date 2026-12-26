#requires -Version 5.1
# Exercise the legacy Windows font mapper in a private process.
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$StaticDir, [string]$CompactDir, [switch]$UseInstalled)
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Windows GDI is required.' }
$path = (Resolve-Path -LiteralPath $StaticDir).ProviderPath
Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;

public static class SoraTCGdi {
    const uint Private = 16;
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode)]
    static extern int AddFontResourceEx(string file, uint flags, IntPtr reserved);
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode)]
    static extern bool RemoveFontResourceEx(string file, uint flags, IntPtr reserved);
    [DllImport("gdi32.dll")] static extern IntPtr CreateCompatibleDC(IntPtr device);
    [DllImport("gdi32.dll")] static extern bool DeleteDC(IntPtr dc);
    [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr obj);
    [DllImport("gdi32.dll")] static extern IntPtr SelectObject(IntPtr dc, IntPtr obj);
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode)]
    static extern IntPtr CreateFont(int height, int width, int escapement, int orientation, int weight,
        uint italic, uint underline, uint strike, uint charset, uint precision, uint clip,
        uint quality, uint pitch, string family);
    [DllImport("gdi32.dll", CharSet=CharSet.Unicode)]
    static extern uint GetGlyphIndices(IntPtr dc, string text, int length, [Out] ushort[] gids, uint flags);
    [DllImport("gdi32.dll")]
    static extern uint GetFontData(IntPtr dc, uint table, uint offset, [Out] byte[] data, uint count);

    static void Test(IntPtr dc, string file, string family, int weight, uint italic, uint charset) {
        IntPtr font = CreateFont(-48, 0, 0, 0, weight, italic, 0, 0, charset, 4, 0, 5, 0, family);
        if (font == IntPtr.Zero) throw new Exception("CreateFont failed for " + file);
        IntPtr old = SelectObject(dc, font);
        try {
            if (old == IntPtr.Zero || old == new IntPtr(-1))
                throw new Exception("Cannot select " + file);
            // A synthesized Bold can return the requested family and weight.
            // Compare the bytes Windows actually selected with the shipped face.
            byte[] expected = File.ReadAllBytes(file);
            byte[] actual = new byte[expected.Length];
            if (GetFontData(dc, 0, 0, null, 0) != expected.Length ||
                GetFontData(dc, 0, 0, actual, (uint)actual.Length) != actual.Length)
                throw new Exception("Unexpected font length for " + file);
            for (int i=0; i<expected.Length; ++i)
                if (expected[i] != actual[i]) throw new Exception("Wrong face for " + file);
            string text = "Sora123\u0192";
            if (charset == 136) text += "\u81fa\u7063\u9999\u6e2f\u3105\u3002";
            ushort[] ids = new ushort[text.Length];
            if (GetGlyphIndices(dc, text, text.Length, ids, 1) != text.Length ||
                Array.IndexOf(ids, (ushort)0xffff)>=0 || Array.IndexOf(ids, (ushort)0)>=0)
                throw new Exception("Missing GDI glyph in " + file);
            Console.WriteLine("GDI PASS {0} charset {1}", Path.GetFileName(file), charset);
        } finally {
            if (old != IntPtr.Zero && old != new IntPtr(-1)) SelectObject(dc, old);
            DeleteObject(font);
        }
    }

    public static void Run(string directory, bool compact, bool installed) {
        var added = new List<string>();
        IntPtr dc = IntPtr.Zero;
        try {
            foreach (string file in Directory.GetFiles(directory, "SoraTC*.ttf")) {
                if (installed) continue;
                if (AddFontResourceEx(file, Private, IntPtr.Zero) < 1)
                    throw new Exception("Private font registration failed for " + file);
                added.Add(file);
            }
            string[] families = compact ? new[]{"Sora TC Compact"} : new[]{"Sora TC","Sora TC Ext"};
            if (!installed && added.Count != 4 * families.Length) throw new Exception("Incomplete static family");
            dc = CreateCompatibleDC(IntPtr.Zero);
            if (dc == IntPtr.Zero) throw new Exception("CreateCompatibleDC failed");
            foreach (string family in families)
                foreach (int weight in new[]{400,700})
                    for (uint italic=0; italic<2; ++italic) {
                        string role = weight==700 ? "Bold" : italic==1 ? "" : "Regular";
                        if (italic==1) role += "Italic";
                        string file = Path.Combine(directory, family.Replace(" ","")+"-"+role+".ttf");
                        Test(dc,file,family,weight,italic,1);
                        if (family!="Sora TC Ext") Test(dc,file,family,weight,italic,136);
                    }
        } finally {
            if (dc != IntPtr.Zero) DeleteDC(dc);
            foreach (string file in added) RemoveFontResourceEx(file, Private, IntPtr.Zero);
        }
    }
}
'@
[SoraTCGdi]::Run($path, $false, $UseInstalled.IsPresent)
if ($CompactDir) {
    [SoraTCGdi]::Run((Resolve-Path -LiteralPath $CompactDir).ProviderPath, $true, $UseInstalled.IsPresent)
}
