#requires -Version 5.1
# Inspect only the new document exported by the local Word test.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Path,
    [Parameter(Mandatory=$true)][string]$StaticDir,
    [Parameter(Mandatory=$true)][string]$Cases
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT' -or $PSVersionTable.PSEdition -ne 'Desktop' -or
    [Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') {
    throw 'Use Windows PowerShell 5.1 with -STA.'
}
Add-Type -AssemblyName WindowsBase,PresentationCore,PresentationFramework,System.Xaml,ReachFramework,System.Printing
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
Add-Type -ReferencedAssemblies $references -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Windows;
using System.Windows.Documents;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Xps.Packaging;

public static class SoraTCWordXps {
    // Compare outlines at one em, independent of glyph renumbering in subsets.
    static string Shape(GlyphTypeface face, ushort id) {
        if (id == 0) throw new Exception("Missing glyph");
        Geometry g = face.GetGlyphOutline(id, 1000, 1000);
        if (g == null || g.IsEmpty()) return "";
        return g.GetOutlinedPathGeometry().ToString(CultureInfo.InvariantCulture);
    }

    // Replay each run in black without its clipping, opacity or overlapping
    // elements. Compare this reference with the actual page at 192 dpi.
    const int Scale = 2;
    static byte[] Raster(Visual source, int width, int height) {
        var image = new RenderTargetBitmap(width, height, 96*Scale, 96*Scale, PixelFormats.Pbgra32);
        image.Render(source);
        var pixels = new byte[width * height * 4];
        image.CopyPixels(pixels, width * 4, 0);
        return pixels;
    }

    static void CheckInk(FixedPage page, List<Glyphs> runs, string label) {
        if (!(page.Width > 0 && page.Height > 0 && page.Width <= 1200 && page.Height <= 1600))
            throw new Exception(label + " has unexpected page dimensions");
        int width = (int)Math.Ceiling(page.Width * Scale), height = (int)Math.Ceiling(page.Height * Scale);
        var bounds = new Rect(0, 0, page.Width, page.Height);
        var boxes = new List<Rect>();
        var proof = new DrawingVisual();
        using (DrawingContext dc = proof.RenderOpen()) {
            foreach (Glyphs item in runs) {
                GlyphRun run = item.ToGlyphRun();
                if (run.IsSideways || (run.BidiLevel & 1) != 0)
                    throw new Exception(label + " has unexpected writing direction");
                var transform = item.TransformToAncestor(page) as Transform;
                if (transform == null) throw new Exception(label + " has a non-affine transform");
                dc.PushTransform(transform);
                dc.DrawGlyphRun(Brushes.Black, run);
                dc.Pop();
                double x = run.BaselineOrigin.X;
                for (int i = 0; i < run.GlyphIndices.Count; ++i) {
                    var g = run.GlyphTypeface.GetGlyphOutline(run.GlyphIndices[i], run.FontRenderingEmSize,
                                                               run.FontRenderingEmSize);
                    if (g != null && !g.IsEmpty()) {
                        var offset = run.GlyphOffsets == null ? new Point() : run.GlyphOffsets[i];
                        Rect box = g.Bounds;
                        box.Offset(x + offset.X, run.BaselineOrigin.Y - offset.Y);
                        box = transform.TransformBounds(box);
                        if (!bounds.Contains(box) || box.Width <= 0 || box.Height <= 0)
                            throw new Exception(label + " has an off-page or collapsed glyph");
                        boxes.Add(box);
                    }
                    x += run.AdvanceWidths[i];
                }
            }
        }
        var expected = Raster(proof, width, height);
        var printed = Raster(page, width, height);
        for (int n = 0; n < boxes.Count; ++n) {
            Rect box = boxes[n];
            long ink = 0, missing = 0;
            for (int y = (int)(box.Top*Scale); y < box.Bottom*Scale && y < height; ++y)
                for (int x = (int)(box.Left*Scale); x < box.Right*Scale && x < width; ++x) {
                    int k = 4 * (y*width + x);
                    int source = expected[k+3] - expected[k];
                    int target = printed[k+3] - printed[k];
                    ink += source;
                    missing += Math.Max(0, source - target);
                }
            if (ink < 255 || missing > ink * 0.15)
                throw new Exception(label + " has missing or clipped ink at glyph " + (n+1));
        }
    }

    static void ReadPage(DependencyObject node, StringBuilder text, List<string> shapes, List<Glyphs> runs) {
        Glyphs glyphs = node as Glyphs;
        if (glyphs != null) {
            GlyphRun run = glyphs.ToGlyphRun();
            if (run == null || run.GlyphTypeface.FontUri.Scheme != "pack" ||
                run.GlyphTypeface.StyleSimulations != StyleSimulations.None ||
                glyphs.StyleSimulations != StyleSimulations.None)
                throw new Exception("Non-embedded or simulated face in Word XPS");
            text.Append(glyphs.UnicodeString);
            runs.Add(glyphs);
            foreach (ushort id in run.GlyphIndices) {
                string outline = Shape(run.GlyphTypeface, id);
                if (outline.Length > 0) shapes.Add(outline);
            }
        }
        for (int i = 0; i < VisualTreeHelper.GetChildrenCount(node); ++i)
            ReadPage(VisualTreeHelper.GetChild(node, i), text, shapes, runs);
    }

    static string Compact(string s) {
        var result = new StringBuilder();
        foreach (char c in s) if (!Char.IsWhiteSpace(c)) result.Append(c);
        return result.ToString();
    }

    public static void Check(string path, string[] files, string[] texts) {
        if (texts.Length != 8 || files.Length != texts.Length) throw new Exception("Expected eight cases");
        using (var input = new XpsDocument(path, FileAccess.Read)) {
            var sequence = input.GetFixedDocumentSequence();
            if (sequence.References.Count != 1) throw new Exception("Expected one document");
            var document = sequence.References[0].GetDocument(false);
            if (document.Pages.Count != files.Length) throw new Exception("Expected eight Word pages");
            int checkedCount = 0;
            for (int p = 0; p < files.Length; ++p) {
                var page = document.Pages[p].GetPageRoot(false);
                page.Measure(new Size(page.Width, page.Height));
                page.Arrange(new Rect(0,0,page.Width,page.Height));
                page.UpdateLayout();
                var text = new StringBuilder();
                var actual = new List<string>();
                var runs = new List<Glyphs>();
                ReadPage(page, text, actual, runs);
                string expected = Compact(texts[p]);
                string label = "Word XPS page " + (p+1) + " (" + Path.GetFileName(files[p]) + ")";
                if (Compact(text.ToString()) != expected)
                    throw new Exception(label + " has different or unsearchable text");
                var reference = new GlyphTypeface(new Uri(files[p], UriKind.Absolute));
                int offset = 0;
                for (int i = 0; i < expected.Length; ++i) {
                    int scalar = Char.ConvertToUtf32(expected, i);
                    if (scalar > 65535) ++i;
                    ushort id;
                    if (!reference.CharacterToGlyphMap.TryGetValue(scalar, out id) ||
                        offset >= actual.Count || actual[offset] != Shape(reference, id))
                        throw new Exception(label + " outline differs at U+" + scalar.ToString("X"));
                    ++offset;
                }
                if (offset != actual.Count) throw new Exception(label + " contains extra ink");
                CheckInk(page, runs, label);
                checkedCount += offset;
            }
            Console.WriteLine("PASS Word XPS, 8 pages and {0} matching visible glyphs", checkedCount);
        }
    }
}
'@
$rows = Get-Content -LiteralPath $Cases -Encoding UTF8 -Raw | ConvertFrom-Json
$files = foreach ($row in $rows) { (Get-Item -LiteralPath (Join-Path $StaticDir $row.File)).FullName }
[SoraTCWordXps]::Check((Get-Item -LiteralPath $Path).FullName, [string[]]$files, [string[]]$rows.Text)
