// .NET Framework 4.8, STA. See check_tc_print.ps1 for assembly references and an example.
namespace SoraTC.Windows
{
    using System;
    using System.Collections.Generic;
    using System.Globalization;
    using System.IO;
    using System.IO.Packaging;
    using System.Windows;
    using System.Windows.Documents;
    using System.Windows.Media;
    using System.Windows.Xps.Packaging;
    using System.Xml;

    /// <summary>
    /// Write simple fixed pages of positioned Glyphs using the XPS packaging API.
    /// The WPF visual serializer can replace valid surrogate pairs with spaces.
    /// Write each original string and its cluster specification together instead.
    /// </summary>
    public static class SoraTcXps
    {
        const string Xps = "http://schemas.microsoft.com/xps/2005/06";

        public static void Write(FixedPage page, string outputPath)
        {
            Write(new[] { page }, outputPath);
        }

        /// <summary>
        /// Accepts white or unpainted pages with direct, untransformed Glyphs children,
        /// explicit origins, solid fills and local, installable fonts. Supply the
        /// original Indices, including clusters for supplementary text. The target
        /// must be a new .xps file. No output is published until readback succeeds.
        /// </summary>
        public static void Write(IEnumerable<FixedPage> pages, string outputPath)
        {
            if (pages == null) throw new ArgumentNullException("pages");
            string destination = Path.GetFullPath(outputPath);
            if (!String.Equals(Path.GetExtension(destination), ".xps", StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("Expected an .xps path.", "outputPath");
            if (File.Exists(destination) || Directory.Exists(destination))
                throw new IOException("The output already exists: " + destination);
            var originals = new List<FixedPage>(pages);
            if (originals.Count == 0 || originals.Contains(null))
                throw new ArgumentException("Provide one or more fixed pages.", "pages");

            var expected = new List<List<Glyphs>>(originals.Count);
            string temporary = Path.Combine(Path.GetDirectoryName(destination), Guid.NewGuid().ToString("N") + ".xps");
            bool created = false;
            try {
                using (var package = Package.Open(temporary, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None)) {
                    created = true;
                    using (var xps = new XpsDocument(package, CompressionOption.Normal)) {
                        var sequence = xps.AddFixedDocumentSequence();
                        var document = sequence.AddFixedDocument();
                        foreach (var page in originals)
                            expected.Add(WritePage(page, document.AddFixedPage()));
                        document.Commit();
                        sequence.Commit();
                    }
                }
                Verify(temporary, originals, expected);
                File.Move(temporary, destination);
                created = false;
            } finally {
                if (created) File.Delete(temporary);
            }
        }

        sealed class PageFont
        {
            internal GlyphTypeface Face;
            internal readonly SortedSet<ushort> Ids = new SortedSet<ushort> { 0 };
            internal string Part;

            internal void Embed(IXpsFixedPageWriter page)
            {
                byte[] bytes = Face.ComputeSubset(Ids);
                var resource = page.AddFont(false);
                Part = resource.Uri.OriginalString;
                resource.GetStream().Write(bytes, 0, bytes.Length);
                resource.Commit();
            }
        }

        static void CheckLayout(FrameworkElement item)
        {
            if (item.Visibility != Visibility.Visible || item.Opacity != 1 || item.OpacityMask != null ||
                item.Clip != null || item.ClipToBounds || item.Effect != null ||
                !item.RenderTransform.Value.IsIdentity || !item.LayoutTransform.Value.IsIdentity ||
                item.Margin != new Thickness() || item.FlowDirection != FlowDirection.LeftToRight ||
                FixedPage.GetNavigateUri(item) != null)
                throw new NotSupportedException("Use plain, untransformed FixedPage and Glyphs elements.");
        }

        static bool Finite(double value)
        {
            return !Double.IsInfinity(value) && !Double.IsNaN(value);
        }

        static GlyphRun CheckRun(Glyphs g)
        {
            if (g == null) throw new NotSupportedException("Only direct Glyphs children are supported.");
            CheckLayout(g);
            var brush = g.Fill as SolidColorBrush;
            if (brush == null || brush.Opacity != 1 || !Finite(g.OriginX) || !Finite(g.OriginY) ||
                !Finite(g.FontRenderingEmSize) || g.FontRenderingEmSize <= 0 ||
                !Double.IsNaN(FixedPage.GetLeft(g)) || !Double.IsNaN(FixedPage.GetTop(g)) ||
                !Double.IsNaN(FixedPage.GetRight(g)) || !Double.IsNaN(FixedPage.GetBottom(g)) ||
                !Double.IsNaN(g.Width) || !Double.IsNaN(g.Height) ||
                g.StyleSimulations != StyleSimulations.None || !String.IsNullOrEmpty(g.DeviceFontName))
                throw new NotSupportedException("Use explicit glyph origins, a solid fill and a real font face.");

            string text = g.UnicodeString;
            if (String.IsNullOrEmpty(text)) throw new InvalidDataException("A glyph run needs its original text.");
            XmlConvert.VerifyXmlChars(text);
            var run = g.ToGlyphRun();
            if (run == null || run.GlyphIndices.Count == 0)
                throw new InvalidDataException("Empty glyph run.");
            for (int i = 0; i < text.Length; i++) {
                if (!Char.IsHighSurrogate(text[i])) continue;
                if (run.ClusterMap == null || run.ClusterMap.Count != text.Length ||
                    run.ClusterMap[i] != run.ClusterMap[i + 1])
                    throw new InvalidDataException("A UTF-16 surrogate pair must share a glyph cluster.");
                i++;
            }
            var face = run.GlyphTypeface;
            if (!face.FontUri.IsFile || face.EmbeddingRights != FontEmbeddingRight.Installable ||
                face.StyleSimulations != StyleSimulations.None)
                throw new NotSupportedException("Expected a local font with installable embedding rights.");
            return run;
        }

        // Some readers render a run with multiple supplementary characters
        // correctly but lose text during extraction. Only split simple runs
        // of nominal glyphs. Keep shaping and explicit positioning intact.
        static string[] SimpleIndices(Glyphs g, GlyphRun run)
        {
            string text = g.UnicodeString;
            int count = run.GlyphIndices.Count;
            if (g.IsSideways || g.BidiLevel != 0 || !String.IsNullOrEmpty(g.CaretStops) ||
                String.IsNullOrEmpty(g.Indices) || count < 2 || count >= text.Length ||
                run.ClusterMap == null || run.ClusterMap.Count != text.Length)
                return null;

            string[] ids = g.Indices.Split(';');
            if (ids.Length != count) return null;
            int glyph = 0;
            for (int pos = 0; pos < text.Length; glyph++) {
                if (glyph >= count || run.ClusterMap[pos] != glyph) return null;
                bool pair = Char.IsHighSurrogate(text[pos]);
                string spec = ids[glyph].Trim();
                if (pair) {
                    if (run.ClusterMap[pos + 1] != glyph) return null;
                    if (spec.StartsWith("(2:1)", StringComparison.Ordinal)) spec = spec.Substring(5).Trim();
                    else if (spec.StartsWith("(2)", StringComparison.Ordinal)) spec = spec.Substring(3).Trim();
                    else return null;
                }
                ushort id, nominal;
                if (!UInt16.TryParse(spec, NumberStyles.None, CultureInfo.InvariantCulture, out id) ||
                    id != run.GlyphIndices[glyph] ||
                    !run.GlyphTypeface.CharacterToGlyphMap.TryGetValue(Char.ConvertToUtf32(text, pos), out nominal) ||
                    nominal != id)
                    return null;
                pos += pair ? 2 : 1;
            }
            return glyph == count ? ids : null;
        }

        static IEnumerable<Glyphs> Segments(Glyphs g, GlyphRun run)
        {
            var ids = SimpleIndices(g, run);
            if (ids == null) {
                yield return g;
                yield break;
            }
            string text = g.UnicodeString;
            double advance = 0;
            int glyph = 0, pos = 0;
            while (pos < text.Length) {
                int firstGlyph = glyph, firstChar = pos;
                double x = g.OriginX + advance;
                // One supplementary scalar, or a contiguous span of BMP text.
                if (Char.IsHighSurrogate(text[pos])) {
                    pos += 2;
                    advance += run.AdvanceWidths[glyph++];
                } else {
                    while (pos < text.Length && !Char.IsHighSurrogate(text[pos])) {
                        pos++;
                        advance += run.AdvanceWidths[glyph++];
                    }
                }
                yield return new Glyphs {
                    FontUri = run.GlyphTypeface.FontUri, FontRenderingEmSize = g.FontRenderingEmSize,
                    Fill = g.Fill, Language = g.Language, StyleSimulations = g.StyleSimulations,
                    OriginX = x, OriginY = g.OriginY,
                    UnicodeString = text.Substring(firstChar, pos - firstChar),
                    Indices = String.Join(";", ids, firstGlyph, glyph - firstGlyph)
                };
            }
        }

        static List<Glyphs> WritePage(FixedPage page, IXpsFixedPageWriter target)
        {
            page.VerifyAccess();
            CheckLayout(page);
            var background = page.Background as SolidColorBrush;
            if (!Finite(page.Width) || !Finite(page.Height) || page.Width <= 0 || page.Height <= 0 ||
                page.PrintTicket != null || (page.Background != null &&
                (background == null || (background.Color != Colors.White && background.Color.A != 0))))
                throw new NotSupportedException("Use explicit page dimensions, a white background and no print ticket.");

            // Subset once per face per page. Preserve WPF's original glyph IDs,
            // including glyphs selected by shaping rather than the nominal cmap.
            var fonts = new Dictionary<Uri, PageFont>();
            var runs = new List<Glyphs>();
            foreach (UIElement child in page.Children) {
                var g = child as Glyphs;
                var run = CheckRun(g);
                var face = run.GlyphTypeface;
                PageFont font;
                if (!fonts.TryGetValue(face.FontUri, out font)) {
                    font = new PageFont { Face = face };
                    fonts.Add(face.FontUri, font);
                }
                foreach (ushort id in run.GlyphIndices) {
                    if (id == 0 || id >= face.GlyphCount)
                        throw new InvalidDataException("Missing glyph in " + face.FontUri);
                    font.Ids.Add(id);
                }
                runs.AddRange(Segments(g, run));
            }
            foreach (var font in fonts.Values) font.Embed(target);

            XmlWriter xml = target.XmlWriter;
            xml.WriteStartElement("FixedPage", Xps);
            xml.WriteAttributeString("Width", XmlConvert.ToString(page.Width));
            xml.WriteAttributeString("Height", XmlConvert.ToString(page.Height));
            Language(xml, page);
            foreach (var g in runs) {
                xml.WriteStartElement("Glyphs", Xps);
                Language(xml, g);
                xml.WriteAttributeString("FontUri", fonts[g.ToGlyphRun().GlyphTypeface.FontUri].Part);
                xml.WriteAttributeString("FontRenderingEmSize", XmlConvert.ToString(g.FontRenderingEmSize));
                xml.WriteAttributeString("OriginX", XmlConvert.ToString(g.OriginX));
                xml.WriteAttributeString("OriginY", XmlConvert.ToString(g.OriginY));
                xml.WriteAttributeString("Fill", ((SolidColorBrush)g.Fill).Color.ToString());
                if (g.IsSideways) xml.WriteAttributeString("IsSideways", "true");
                if (g.BidiLevel != 0) xml.WriteAttributeString("BidiLevel", XmlConvert.ToString(g.BidiLevel));
                if (!String.IsNullOrEmpty(g.Indices)) xml.WriteAttributeString("Indices", g.Indices);
                if (!String.IsNullOrEmpty(g.CaretStops)) xml.WriteAttributeString("CaretStops", g.CaretStops);
                // Escape the XAML markup-extension introducer separately from XML escaping.
                string text = g.UnicodeString;
                xml.WriteAttributeString("UnicodeString", text[0] == '{' ? "{}" + text : text);
                xml.WriteEndElement();
            }
            xml.WriteEndElement();
            xml.Flush();
            target.Commit();
            return runs;
        }

        static void Language(XmlWriter xml, FrameworkElement item)
        {
            xml.WriteAttributeString("xml", "lang", "http://www.w3.org/XML/1998/namespace", item.Language.IetfLanguageTag);
        }

        static bool Same<T>(IList<T> a, IList<T> b)
        {
            if (a == null || b == null) return a == b;
            if (a.Count != b.Count) return false;
            for (int i = 0; i < a.Count; i++)
                if (!EqualityComparer<T>.Default.Equals(a[i], b[i])) return false;
            return true;
        }

        static void Verify(string path, List<FixedPage> originals, List<List<Glyphs>> expected)
        {
            using (var xps = new XpsDocument(path, FileAccess.Read)) {
                var sequence = xps.GetFixedDocumentSequence();
                if (sequence.References.Count != 1) throw new InvalidDataException("Unexpected XPS document count.");
                var document = sequence.References[0].GetDocument(false);
                if (document.Pages.Count != originals.Count) throw new InvalidDataException("XPS page count changed.");
                for (int p = 0; p < originals.Count; p++) {
                    FixedPage source = originals[p], output = document.Pages[p].GetPageRoot(false);
                    if (source.Width != output.Width || source.Height != output.Height ||
                        expected[p].Count != output.Children.Count)
                        throw new InvalidDataException("XPS page layout changed on page " + (p + 1));
                    for (int i = 0; i < expected[p].Count; i++) {
                        var a = expected[p][i];
                        var b = (Glyphs)output.Children[i];
                        var first = a.ToGlyphRun();
                        var second = b.ToGlyphRun();
                        if (a.UnicodeString != b.UnicodeString || a.OriginX != b.OriginX || a.OriginY != b.OriginY ||
                            a.FontRenderingEmSize != b.FontRenderingEmSize || a.BidiLevel != b.BidiLevel ||
                            a.IsSideways != b.IsSideways || second == null || second.GlyphTypeface.FontUri.Scheme != "pack" ||
                            !Same(first.GlyphIndices, second.GlyphIndices) || !Same(first.ClusterMap, second.ClusterMap) ||
                            !Same(first.AdvanceWidths, second.AdvanceWidths) || !Same(first.GlyphOffsets, second.GlyphOffsets) ||
                            !Same(first.CaretStops, second.CaretStops))
                            throw new InvalidDataException("XPS readback mismatch on page " + (p + 1) + ", run " + (i + 1));
                    }
                }
            }
        }
    }
}
