using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

public static class SoraBurmeseProof
{
    static FormattedText Format(string text, Typeface face)
    {
        return new FormattedText(text, CultureInfo.GetCultureInfo("my-MM"), FlowDirection.LeftToRight,
                                 face, 48, Brushes.Black, 1.0);
    }

    // Inspect the actual runs. A successful typeface lookup alone cannot rule out fallback.
    static void Collect(Drawing drawing, string file, List<ushort> ids, List<double> advances)
    {
        var group = drawing as DrawingGroup;
        if (group != null)
            foreach (var child in group.Children) Collect(child, file, ids, advances);
        var glyphs = drawing as GlyphRunDrawing;
        if (glyphs == null) return;
        var run = glyphs.GlyphRun;
        var actual = run.GlyphTypeface;
        if (!String.Equals(actual.FontUri.LocalPath, file, StringComparison.OrdinalIgnoreCase) ||
            actual.StyleSimulations != StyleSimulations.None)
            throw new Exception("Fallback or simulated face in " + file + " using " + actual.FontUri);
        ids.AddRange(run.GlyphIndices);
        advances.AddRange(run.AdvanceWidths);
    }

    static FormattedText DigitRow(string familyName, Typeface face, string file,
                                  IDictionary<int, ushort> map, TextWriter log)
    {
        const string burmese = "၀၁၂၃၄၅၆၇၈၉";
        const string ascii = "0123456789";
        var text = familyName + "  " + burmese + "  " + ascii;
        var row = Format(text, face);
        // my-MM can localize ASCII digits. Keep the comparison's ASCII span literal.
        row.SetNumberSubstitution(new NumberSubstitution(NumberCultureSource.Text, null,
                                  NumberSubstitutionMethod.European), text.Length - ascii.Length, ascii.Length);
        var drawing = new DrawingGroup();
        using (var dc = drawing.Open()) dc.DrawText(row, new Point());
        var ids = new List<ushort>();
        Collect(drawing, file, ids, new List<double>());
        int start = ids.IndexOf(map[burmese[0]]);
        int end = ids.Count - ascii.Length;
        if (start < 0 || start + burmese.Length > end)
            throw new Exception("Missing digit row in " + file);
        for (int i = 0; i < ascii.Length; ++i)
            if (ids[start + i] != map[burmese[i]] || ids[end + i] != map[ascii[i]] ||
                ids[start + i] == ids[end + i])
                throw new Exception("Unexpected digit substitution in " + file);
        log.WriteLine("DIGITS\t{0}\t{1}\t{2}", file, String.Join(",", ids.GetRange(start, burmese.Length)),
                      String.Join(",", ids.GetRange(end, ascii.Length)));
        return row;
    }

    static int Check(string familyName, string file, string png, bool italic, int weight, TextWriter log)
    {
        var directory = new Uri(Path.GetDirectoryName(file) + Path.DirectorySeparatorChar);
        var family = new FontFamily(directory, "./#" + familyName);
        var face = new Typeface(family, italic ? FontStyles.Italic : FontStyles.Normal,
                                FontWeight.FromOpenTypeWeight(weight), FontStretches.Normal);
        if (!File.Exists(file)) throw new FileNotFoundException("Missing private font", file);
        var map = new GlyphTypeface(new Uri(file)).CharacterToGlyphMap;
        var ka = map['က'];
        const string word = "ကြယ်ရောင်";
        var single = Format(word, face);
        var pair = Format(word + "\n" + word, face);
        var samples = new List<string> { "ကေ", "ကြ", "င်္က", "က္က", word, "၀၁၂၃၄၅၆၇၈၉" };
        var rows = new List<FormattedText> { pair };
        foreach (var line in new[] {
            "မင်္ဂလာပါ မြန်မာစာ ကျောင်း ကမ္ဘာ",
            "ကြည့်ရှု ရွှဲ ရှူး မြှိုက် ငြှိမ်း",
            "ဘဲမြှီး စက္ကန့်၂ အမိန့်ညွှန်ကြားချက်",
            "ဉ ဉကု ဉစု ဉပု ဉစုံ ဉမှ ဉမျှ ဉမြန်",
            "ခေါ်” ပေါ်’ ပေါ်% ပေါ်! ပေါ်) ဉ, ဉ]"
        }) {
            rows.Add(Format(line, face));
            samples.AddRange(line.Split(' '));
        }
        rows.Add(DigitRow(familyName, face, file, map, log));
        // Keep the 48-unit size and leave room for both families' line metrics.
        int width = 0, height = 24;
        foreach (var row in rows)
        {
            width = Math.Max(width, (int)Math.Ceiling(row.Width) + 48);
            height += (int)Math.Ceiling(row.Height) + 8;
        }
        var visual = new DrawingVisual();
        using (var dc = visual.RenderOpen())
        {
            dc.DrawRectangle(Brushes.White, null, new Rect(0, 0, width, height));
            double y = 16;
            foreach (var row in rows)
            {
                dc.DrawText(row, new Point(24, y));
                y += Math.Ceiling(row.Height) + 8;
            }
        }
        var bitmap = new RenderTargetBitmap(width, height, 96, 96, PixelFormats.Pbgra32);
        bitmap.Render(visual);
        var encoder = new PngBitmapEncoder();
        encoder.Frames.Add(BitmapFrame.Create(bitmap));
        using (var stream = File.Create(png)) encoder.Save(stream);

        // Compare the ink height with the actual default baseline step, without setting LineHeight.
        var ink = single.BuildGeometry(new Point()).Bounds;
        if (ink.IsEmpty || ink.Height <= 0 || pair.Height - single.Height <= ink.Height)
            throw new Exception("Blank or overlapping lines in " + file);
        foreach (var text in samples)
        {
            try
            {
                CheckSample(text, face, file, map, ka, log);
            }
            catch (Exception error)
            {
                throw new InvalidOperationException("Sample [" + text + "]: " + error.Message, error);
            }
        }
        log.WriteLine("PASS\t{0}\t{1} samples\tline step {2:F3} em\t{3}", file, samples.Count,
                      (pair.Height - single.Height) / 48, png);
        return samples.Count;
    }

    static void CheckSample(string text, Typeface face, string file, IDictionary<int, ushort> map,
                            ushort ka, TextWriter log)
    {
        var group = new DrawingGroup();
        var sample = Format(text, face);
        using (var dc = group.Open()) dc.DrawText(sample, new Point());
        var ids = new List<ushort>();
        var advances = new List<double>();
        Collect(group, file, ids, advances);
        if (ids.Count == 0 || ids.Contains(0) || ids.Contains(map['◌']) || ids.Contains(map['္']))
            throw new Exception("Missing or unshaped glyphs in " + text + " in " + file);
        if ((text == "ကေ" || text == "ကြ") && (ids.Count != 2 || ids[1] != ka))
            throw new Exception("Expected reordering in " + text + " in " + file);
        if ((text == "င်္က" || text == "က္က") && (ids.Count != 2 || ids[0] != ka || ids[1] == ka))
            throw new Exception("Expected kinzi or stacked consonant in " + text + " in " + file);
        if (Char.IsPunctuation(text[text.Length - 1]))
        {
            log.WriteLine(String.Format(CultureInfo.InvariantCulture,
                "PUNCT\t{0}\t{1}\twidth={2:F3}\tupem=1000", file, text, sample.Width * 1000 / 48));
        }
        else if (text[0] == 'ဉ')
        {
            if (ids[0] != map['ဉ'] || advances.Count != ids.Count || advances[0] <= 0)
                throw new Exception("Expected a measurable initial NYA in " + text + " in " + file);
            // Report actual WPF spacing in design units for comparison with the 1000 UPM fonts.
            log.WriteLine(String.Format(CultureInfo.InvariantCulture,
                "NYA\t{0}\t{1}\tgid={2}\tadvance={3:F3}\twidth={4:F3}\tupem=1000",
                file, text, ids[0], advances[0] * 1000 / 48, sample.Width * 1000 / 48));
        }
    }

    public static int Run(string familyName, string fonts, string output)
    {
        if (familyName != "Sora" && familyName != "Sora Burmese")
            throw new ArgumentException("Expected Sora or Sora Burmese.");
        string prefix = familyName.Replace(' ', '-');
        fonts = Path.GetFullPath(fonts);
        output = Directory.CreateDirectory(output).FullName;
        var weights = new[] { "Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold" };
        int passed = 0, failed = 0, runs = 0;
        using (var log = new StreamWriter(Path.Combine(output, prefix + ".log"), false, new UTF8Encoding(false)))
        {
            log.AutoFlush = true;
            log.WriteLine("{0} | {1} | CLR {2} | {3} | DIGITS", familyName, Environment.OSVersion,
                          Environment.Version, typeof(FormattedText).Assembly.FullName);
            foreach (var format in new[] { "variable", "ttf", "otf" })
            foreach (bool italic in new[] { false, true })
            for (int i = 0; i < weights.Length; ++i)
            {
                int weight = (i + 1) * 100;
                if (format == "variable" && weight != 400) continue;
                string style = italic ? (weight == 400 ? "Italic" : weights[i] + "Italic") : weights[i];
                string name = format == "variable"
                    ? (italic ? "Sora-Italic[wght].ttf" : "Sora[wght].ttf")
                    : "Sora-" + style + "." + format;
                string file = Path.Combine(fonts, format, name);
                string png = Path.Combine(output, prefix + "-" + format + "-" + style + ".png");
                try
                {
                    runs += Check(familyName, file, png, italic, weight, log);
                    ++passed;
                }
                catch (Exception error)
                {
                    ++failed;
                    log.WriteLine("FAIL\t{0}\t{1}", file, error);
                    Console.Error.WriteLine("FAIL {0}: {1}", file, error.Message);
                }
            }
            string summary = String.Format("{0}: {1}/34 faces passed, {2} failed, {3} samples passed.",
                                           familyName, passed, failed, runs);
            log.WriteLine(summary);
            Console.WriteLine(summary);
        }
        return passed == 34 && failed == 0 ? 0 : 1;
    }

    [STAThread]
    public static int Main(string[] args)
    {
        if (args.Length != 3)
        {
            Console.Error.WriteLine("Usage: WpfProof FAMILY FONT_ROOT OUTPUT_DIRECTORY");
            return 2;
        }
        try
        {
            return Run(args[0], args[1], args[2]);
        }
        catch (Exception error)
        {
            Console.Error.WriteLine(error);
            return 2;
        }
    }
}
