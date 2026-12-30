#requires -Version 5.1
# Windows PowerShell -NoProfile -STA -File .\sources\windows\check_tc_print.ps1 -StaticDir <folder>
# Private font collection and a file-backed XPS writer. No printer or installation required.
[CmdletBinding()]
param([Parameter(Mandatory = $true)][string]$StaticDir, [string]$OutputXps,
      [switch]$RequireNative, [switch]$PassThru)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or $PSVersionTable.PSEdition -ne 'Desktop') {
    throw 'Use Windows PowerShell 5.1 on Windows.'
}
if ([Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') {
    throw 'Start Windows PowerShell with -STA.'
}
$directory = (Get-Item -LiteralPath $StaticDir).FullName
Add-Type -AssemblyName WindowsBase, PresentationCore, PresentationFramework, System.Xaml, ReachFramework, System.Printing
$references = @(
    [System.Uri].Assembly.Location
    [System.Xml.XmlReader].Assembly.Location
    [System.Windows.Point].Assembly.Location
    [System.Windows.Media.GlyphRun].Assembly.Location
    [System.Windows.FrameworkElement].Assembly.Location
    [System.Xaml.XamlReader].Assembly.Location
    [System.Windows.Xps.Packaging.XpsDocument].Assembly.Location
    [System.Windows.Xps.XpsDocumentWriter].Assembly.Location
)
$proof = @'
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Windows;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Xps.Packaging;

public static class SoraTCPrint
{
    const int Width = 800, Height = 320, Row = 80, Em = 44;
    const string Latin = "SoraTC123";
    const string Han = "\u81FA\u7063\u9999\u6E2F\u6F22\u5B57";
    const string Rare = "\U00020000\U0002A6A5";
    static readonly string[] Styles = { "Regular", "Bold", "Italic", "BoldItalic" };

    // Resolve by family, weight and slant first. A fallback or a simulated bold/italic
    // can otherwise look fine on the page while the intended face was never loaded.
    static GlyphTypeface Resolve(string directory, string family, int row)
    {
        string file = Path.Combine(directory, family.Replace(" ", "") + "-" + Styles[row] + ".ttf");
        if (!File.Exists(file)) throw new FileNotFoundException("Missing " + file);
        var root = new Uri(directory.TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar);
        var style = row >= 2 ? FontStyles.Italic : FontStyles.Normal;
        var weight = row % 2 == 1 ? FontWeights.Bold : FontWeights.Normal;
        var face = new Typeface(new FontFamily(root, "./#" + family), style, weight, FontStretches.Normal);
        GlyphTypeface actual;
        if (!face.TryGetGlyphTypeface(out actual)) throw new Exception("Cannot resolve " + file);
        if (!actual.FontUri.IsFile || !String.Equals(actual.FontUri.LocalPath, file, StringComparison.OrdinalIgnoreCase)
            || actual.StyleSimulations != StyleSimulations.None || actual.Style != style || actual.Weight != weight)
            throw new Exception("Expected " + file + ", resolved " + actual.FontUri + " " +
                                actual.Style + " " + actual.Weight + " " + actual.StyleSimulations);
        return actual;
    }

    static void Add(FixedPage page, GlyphTypeface face, int row, int x, string text)
    {
        var indices = new List<string>();
        for (int i = 0; i < text.Length; i++) {
            int scalar = Char.ConvertToUtf32(text, i);
            ushort id;
            if (!face.CharacterToGlyphMap.TryGetValue(scalar, out id) || id == 0)
                throw new Exception("Missing U+" + scalar.ToString("X") + " in " + face.FontUri);
            // One supplementary character consumes two UTF-16 code units in XPS.
            indices.Add((scalar > 0xffff ? "(2:1)" : "") + id.ToString(CultureInfo.InvariantCulture));
            if (scalar > 0xffff) i++;
        }
        page.Children.Add(new Glyphs {
            FontUri = face.FontUri, FontRenderingEmSize = Em, Fill = Brushes.Black,
            OriginX = x, OriginY = Row * row + 56,
            UnicodeString = text, Indices = String.Join(";", indices.ToArray())
        });
    }

    static byte[] Render(FixedPage page)
    {
        var size = new Size(Width, Height);
        page.Measure(size);
        page.Arrange(new Rect(size));
        page.UpdateLayout();
        var bitmap = new RenderTargetBitmap(Width, Height, 96, 96, PixelFormats.Pbgra32);
        bitmap.Render(page);
        var pixels = new byte[Width * Height * 4];
        bitmap.CopyPixels(pixels, Width * 4, 0);
        return pixels;
    }

    // Dark pixels over white. Ignore any transparent background in the XPS.
    static long Ink(byte[] pixels, int row, int left, int right)
    {
        long ink = 0;
        for (int y = row * Row; y < (row + 1) * Row; y++)
            for (int x = left; x < right; x++) {
                int offset = 4 * (y * Width + x);
                ink += pixels[offset + 3] - pixels[offset];
            }
        return ink;
    }

    static void CheckInk(byte[] before, byte[] after, int row, int left, int right)
    {
        long source = Ink(before, row, left, right), printed = Ink(after, row, left, right);
        if (source < 10 * 255 || printed < 10 * 255 || Math.Abs(source - printed) > source * 0.20)
            throw new Exception("Missing or changed ink in " + Styles[row] + " at x=" + left +
                                " (source " + source + ", XPS " + printed + ")");
    }

    // Walk the *reopened* page because XPS can nest Glyphs under Canvas elements.
    static void Inspect(DependencyObject node, Dictionary<Uri, int> fonts, List<Glyphs> runs)
    {
        var element = node as Glyphs;
        if (element != null) {
            var run = element.ToGlyphRun();
            if (run == null || run.GlyphTypeface.StyleSimulations != StyleSimulations.None ||
                element.StyleSimulations != StyleSimulations.None)
                throw new Exception("Empty or simulated XPS run.");
            var uri = run.GlyphTypeface.FontUri;
            if (uri.Scheme != "pack") throw new Exception("External font reference " + uri);
            if (!fonts.ContainsKey(uri)) {
                using (var font = run.GlyphTypeface.GetFontStream())
                    if (font.ReadByte() < 0) throw new Exception("Empty font resource " + uri);
                fonts.Add(uri, 0);
            }
            foreach (ushort id in run.GlyphIndices) {
                if (id == 0) throw new Exception("Embedded .notdef in " + uri);
                fonts[uri]++;
            }
            runs.Add(element);
        }
        for (int i = 0; i < VisualTreeHelper.GetChildrenCount(node); i++)
            Inspect(VisualTreeHelper.GetChild(node, i), fonts, runs);
    }

    static string Shape(GlyphRun run, int index)
    {
        Geometry g = run.GlyphTypeface.GetGlyphOutline(run.GlyphIndices[index], 1000, 1000);
        if (g == null || g.IsEmpty()) throw new Exception("Blank XPS outline.");
        return g.GetOutlinedPathGeometry().ToString(CultureInfo.InvariantCulture);
    }

    static string Units(string text)
    {
        if (String.IsNullOrEmpty(text)) return "(empty)";
        return BitConverter.ToString(System.Text.Encoding.BigEndianUnicode.GetBytes(text));
    }

    // Compare a source run to one or more consecutive output runs. Check each
    // UTF-16 position and each glyph independently, including the split points.
    static void Compare(Glyphs source, List<Glyphs> pieces, string label, List<string> stockLosses)
    {
        GlyphRun a = source.ToGlyphRun();
        int u = 0, glyph = 0;
        double x = source.OriginX;
        string text = "";
        foreach (Glyphs piece in pieces) {
            GlyphRun b = piece.ToGlyphRun();
            if (piece.OriginY != source.OriginY || Math.Abs(x - piece.OriginX) > 0.001 ||
                piece.FontRenderingEmSize != source.FontRenderingEmSize)
                throw new Exception(label + " placement changed.");
            for (int j = 0; j < piece.UnicodeString.Length; j++, u++) {
                int before = a.ClusterMap == null ? u : a.ClusterMap[u];
                int after = glyph + (b.ClusterMap == null ? j : b.ClusterMap[j]);
                if (before != after) throw new Exception(label + " cluster map changed.");
                if (source.UnicodeString[u] != ' ' && Shape(a, before) != Shape(b, after - glyph))
                    throw new Exception(label + " outline mismatch at glyph " + (before + 1));
            }
            for (int j = 0; j < b.GlyphIndices.Count; j++, glyph++) {
                if (stockLosses == null && a.AdvanceWidths[glyph] != b.AdvanceWidths[j])
                    throw new Exception(label + " advance changed.");
                x += a.AdvanceWidths[glyph];
            }
            text += piece.UnicodeString;
        }
        if (glyph != a.GlyphIndices.Count) throw new Exception(label + " glyph count changed.");
        if (source.UnicodeString != text) {
            string detail = label + " UTF-16 expected " + Units(source.UnicodeString) +
                            ", recovered " + Units(text);
            if (stockLosses == null || source.UnicodeString != Rare || text != new String(' ', Rare.Length))
                throw new Exception("Unexpected XPS text mismatch. " + detail);
            stockLosses.Add(detail);
        }
    }

    static List<string> Verify(FixedPage page, byte[] before, string path, bool stock)
    {
        using (var input = new XpsDocument(path, FileAccess.Read)) {
            var sequence = input.GetFixedDocumentSequence();
            var document = sequence.References[0].GetDocument(false);
            if (sequence.References.Count != 1 || document.Pages.Count != 1)
                throw new Exception("Expected one XPS page.");
            var printed = document.Pages[0].GetPageRoot(false);
            byte[] after = Render(printed);
            var fonts = new Dictionary<Uri, int>();
            var runs = new List<Glyphs>();
            Inspect(printed, fonts, runs);
            int mainFaces = 0, extFaces = 0;
            foreach (int count in fonts.Values) {
                if (count == Latin.Length + Han.Length) mainFaces++;
                if (count == Rare.Length / 2) extFaces++;
            }
            if (fonts.Count != 8 || mainFaces != 4 || extFaces != 4)
                throw new Exception("Unexpected XPS font or glyph count (" + fonts.Count + " fonts, " +
                                    mainFaces + " main, " + extFaces + " supplementary).");
            int columnsPerRow = stock ? 3 : 4;
            if (runs.Count != Styles.Length * columnsPerRow) throw new Exception("Unexpected XPS run count.");
            var losses = new List<string>();
            string[] columns = { "Latin", "Han", "supplementary Han" };
            for (int row = 0; row < Styles.Length; row++) {
                for (int col = 0; col < columns.Length; col++) {
                    int index = row * columns.Length + col;
                    int count = !stock && col == 2 ? 2 : 1;
                    Compare((Glyphs)page.Children[index], runs.GetRange(row * columnsPerRow + col, count),
                            Styles[row] + " " + columns[col], stock ? losses : null);
                }
                CheckInk(before, after, row, 0, 310);
                for (int i = 0; i < Han.Length; i++)
                    CheckInk(before, after, row, 320 + i * Em, 320 + (i + 1) * Em);
                for (int i = 0; i < Rare.Length / 2; i++)
                    CheckInk(before, after, row, 660 + i * Em, 660 + (i + 1) * Em);
            }
            return losses;
        }
    }

    // Exercise independent inputs which do not occur in the printer control.
    // Include a real space beside supplementary glyphs, and XAML / XML escapes.
    static void CheckAdditionalInputs(string directory, string parent)
    {
        string path = Path.Combine(parent, Guid.NewGuid().ToString("N") + ".xps");
        var ext = Resolve(directory, "Sora TC Ext", 0);
        string[] values = { "A\U00020003 \U0002A6A5B", "{A&B<", Rare, Rare };
        int[] counts = { 5, 1, 2, 1 };
        var pages = new FixedPage[values.Length];
        try {
            for (int i = 0; i < values.Length; i++) {
                pages[i] = new FixedPage { Width = Width, Height = Height };
                Add(pages[i], ext, 0, 20, values[i]);
                var glyphs = (Glyphs)pages[i].Children[0];
                // The short form of the 2:1 cluster is equivalent. An explicit
                // advance is shaped input and must keep the original run intact.
                if (i == 2) glyphs.Indices = glyphs.Indices.Replace("(2:1)", "(2)");
                if (i == 3) glyphs.Indices = glyphs.Indices.Replace(";", ",103;");
            }
            SoraTC.Windows.SoraTcXps.Write(pages, path);
            bool refused = false;
            try { SoraTC.Windows.SoraTcXps.Write(pages[0], path); }
            catch (IOException) { refused = true; }
            if (!refused) throw new Exception("An existing XPS could be overwritten.");
            using (var input = new XpsDocument(path, FileAccess.Read)) {
                var sequence = input.GetFixedDocumentSequence();
                var doc = sequence.References[0].GetDocument(false);
                if (sequence.References.Count != 1 || doc.Pages.Count != values.Length)
                    throw new Exception("Multi-page XPS page count changed.");
                for (int i = 0; i < values.Length; i++) {
                    var printed = doc.Pages[i].GetPageRoot(false);
                    var runs = new List<Glyphs>();
                    Render(printed);
                    Inspect(printed, new Dictionary<Uri, int>(), runs);
                    if (runs.Count != counts[i])
                        throw new Exception("Unexpected mixed text run count on page " + (i + 1));
                    Compare((Glyphs)pages[i].Children[0], runs, "Page " + (i + 1), null);
                }
            }
            File.Delete(path);
            ((Glyphs)pages[0].Children[0]).UnicodeString = "A\uD840";
            refused = false;
            try { SoraTC.Windows.SoraTcXps.Write(pages[0], path); }
            catch (System.Xml.XmlException) { refused = true; }
            if (!refused || File.Exists(path))
                throw new Exception("An isolated high surrogate was accepted.");
        } finally {
            if (File.Exists(path)) File.Delete(path);
        }
        Console.WriteLine("PASS WPF mixed Unicode, escaping, multi-page output, overwrite and invalid input checks.");
    }

    public static int Check(string directory, string path, string control)
    {
        var page = new FixedPage { Width = Width, Height = Height, Background = Brushes.White };
        for (int row = 0; row < Styles.Length; row++) {
            var main = Resolve(directory, "Sora TC", row);
            var ext = Resolve(directory, "Sora TC Ext", row);
            Add(page, main, row, 20, Latin);
            Add(page, main, row, 320, Han);
            Add(page, ext, row, 660, Rare);
        }
        byte[] before = Render(page);
        SoraTC.Windows.SoraTcXps.Write(page, path);
        Verify(page, before, path, false);
        Console.WriteLine("PASS WPF Sora TC XPS: 8 embedded faces, 68 matching outlines, ink, Unicode and clusters verified.");
        CheckAdditionalInputs(directory, Path.GetDirectoryName(path));

        // Keep the Microsoft writer's unmodified file as a separate control.
        using (var output = new XpsDocument(control, FileAccess.ReadWrite))
            XpsDocument.CreateXpsDocumentWriter(output).Write(page);
        var losses = Verify(page, before, control, true);
        if (losses.Count == 0)
            Console.WriteLine("PASS stock WPF writer preserved supplementary text.");
        else
            Console.WriteLine("FAIL stock WPF writer lost supplementary text. " + String.Join(" | ", losses.ToArray()));
        return losses.Count;
    }
}
'@
$writer = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'SoraTcXps.cs') -Encoding UTF8 -Raw
Add-Type -ReferencedAssemblies $references -TypeDefinition ($proof + "`n" + $writer)

$path = if ($OutputXps) {
    $target = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputXps)
    if ([IO.Path]::GetExtension($target) -ne '.xps' -or (Test-Path -LiteralPath $target)) {
        throw 'Choose a new .xps file for the WPF proof.'
    }
    $target
} else {
    Join-Path ([IO.Path]::GetTempPath()) ("SoraTC-" + [Guid]::NewGuid().ToString('N') + ".xps")
}
$control = Join-Path ([IO.Path]::GetDirectoryName($path)) ([IO.Path]::GetFileNameWithoutExtension($path) + '-native.xps')
if (Test-Path -LiteralPath $control) { throw 'Choose a new name for both XPS proofs.' }
try {
    $losses = [SoraTCPrint]::Check($directory, $path, $control)
    if ($losses -gt 0) {
        $message = "Stock WPF writer lost supplementary text in $losses runs. Use the Sora TC exporter."
        if ($RequireNative) { throw $message }
        Write-Warning $message
    }
    if ($PassThru) { $losses }
} finally {
    if (!$OutputXps -and (Test-Path -LiteralPath $path)) { Remove-Item -LiteralPath $path -Force }
    if (!$OutputXps -and (Test-Path -LiteralPath $control)) { Remove-Item -LiteralPath $control -Force }
}
