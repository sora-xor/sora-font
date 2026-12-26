// Compiled by check_multilingual_windows.ps1 using the Windows .NET Framework.
using System;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Gdi = System.Drawing;
using Forms = System.Windows.Forms;

public static class SoraWindows
{
    // Include supplementary planes, combining marks, RTL and contextual scripts.
    // Historical scripts without a Windows language use the invariant culture.
    static readonly string[,] Samples = {
        { "en-US", "Sora AV office 0123456789" }, { "uk-UA", "Ки́їв Украї́на І́гор" },
        { "ru-RU", "молоко́ фо́н ещё́" }, { "he-IL", "שָׁלוֹם עוֹלָם (וַ֚)" },
        { "ar-SA", "الْعَرَبِيَّة" }, { "ur-PK", "نیلا آسمان" },
        { "dv-MV", "ދިވެހި ޤޫ ފޭ" }, { "hy-AM", "Հայերեն" },
        { "ka-GE", "ქართული" }, { "am-ET", "አማርኛ" },
        { "hi-IN", "खिड़की से चाँद दिखा।" }, { "bn-BD", "বাংলা যুক্তাক্ষর" },
        { "th-TH", "ปู่ปลูกต้นไม้" }, { "my-MM", "ကြည့်ရှု ရွှေ မြန်မာစာ ခေါ်”" },
        { "km-KH", "ខ្មែរ សេរី" }, { "bo-CN", "བོད་ཡིག" },
        { "dz-BT", "རྫོང་ཁ" }, { "mn-Mong-CN", "ᠮᠣᠩᠭᠣᠯ" },
        { "", "ᠮᠠᠨᠵᡠ" }, { "", "𒀭𒂗𒆠" }, { "", "𒖨𒖩𒖪" },
        { "", "𐎀𐎁𐎂" }, { "", "𐎠𐎡𐎢" },
        // Keep the first 23 row numbers stable for comparisons with earlier proofs.
        { "bn-BD", "(মেনু)" }, { "he-IL", "(לָאוֹר֙)" },
        { "my-MM", "(နေ့)" }, { "dz-BT", "(རྫོང་ཁ)" }
    };
    public static int SampleCount { get { return Samples.GetLength(0); } }
    const int Width = 920, Row = 100, Size = 42;

    public static string[] SampleRows()
    {
        var lines = new string[SampleCount];
        for (int i = 0; i < lines.Length; i++)
            lines[i] = String.Format("{0,2}  {1,-10}  {2}", i + 1, Samples[i, 0], Samples[i, 1]);
        return lines;
    }

    static CultureInfo Culture(int index)
    {
        return CultureInfo.GetCultureInfo(Samples[index, 0]);
    }

    // Require a meaningful amount of both ink and paper, away from any frame.
    static void CheckPixels(byte[] data, int offset, int row)
    {
        int ink = 0, paper = 0;
        for (int y = 2; y < Row - 2; y++)
            for (int x = 2; x < Width - 2; x++)
            {
                byte channel = data[offset + 4 * (Width * y + x)];
                if (channel < 220) ink++;
                if (channel > 245) paper++;
            }
        if (ink < 12 || paper < Width * Row / 2)
            throw new Exception("Blank or unreadable row for " + Samples[row, 1]);
    }

    static int Inspect(Drawing item, string file, string text)
    {
        var group = item as DrawingGroup;
        int count = 0;
        if (group != null)
            foreach (var child in group.Children) count += Inspect(child, file, text);
        var glyphs = item as GlyphRunDrawing;
        if (glyphs == null) return count;
        var run = glyphs.GlyphRun;
        var actual = run.GlyphTypeface;
        if (!String.Equals(actual.FontUri.LocalPath, file, StringComparison.OrdinalIgnoreCase)
            || actual.StyleSimulations != StyleSimulations.None)
            throw new Exception("Fallback or synthesized font for " + text + " using " + actual.FontUri);
        if (run.GlyphIndices.Contains(0))
            throw new Exception("Missing glyph in " + text);
        return run.GlyphIndices.Count;
    }

    static Typeface PrivateFace(string file, string family, int weight, bool italic)
    {
        var directory = new Uri(Path.GetDirectoryName(file) + Path.DirectorySeparatorChar);
        return new Typeface(new FontFamily(directory, "./#" + family),
            italic ? FontStyles.Italic : FontStyles.Normal,
            FontWeight.FromOpenTypeWeight(weight), FontStretches.Normal);
    }

    public static void Wpf(string file, string png, int weight, bool italic)
    {
        DrawProof(file, null, png, weight, italic);
    }

    public static void DrawProof(string primary, string companion, string png, int weight, bool italic)
    {
        var main = PrivateFace(primary, companion == null ? "Sora" : "Sora Text", weight, italic);
        var asia = companion == null ? null : PrivateFace(companion, "Sora Inner Asia", weight, italic);
        var visual = new DrawingVisual();
        int height = SampleCount * Row;
        using (var page = visual.RenderOpen())
        {
            page.DrawRectangle(Brushes.White, null, new Rect(0, 0, Width, height));
            for (int i = 0; i < SampleCount; i++)
            {
                var culture = Culture(i);
                var direction = culture.TextInfo.IsRightToLeft ? FlowDirection.RightToLeft : FlowDirection.LeftToRight;
                string text = Samples[i, 1];
                // Select the companion for the whole Tibetan or Mongolian row,
                // including its punctuation. Inspect still rejects any fallback.
                bool useAsia = asia != null && System.Text.RegularExpressions.Regex.IsMatch(
                    text, @"[\u0F00-\u0FFF\u1800-\u18AF]");
                var face = useAsia ? asia : main;
                var file = useAsia ? companion : primary;
                var line = new FormattedText(text, culture, direction, face, Size, Brushes.Black, 1.0);
                var group = new DrawingGroup();
                using (var dc = group.Open()) dc.DrawText(line, new Point());
                if (Inspect(group, file, text) == 0) throw new Exception("Empty glyph run for " + text);
                Rect box = group.Bounds;
                if (box.IsEmpty || box.Width > Width - 8 || box.Height > Row - 8)
                    throw new Exception("Invalid ink bounds for " + text);
                // Normalize RTL and LTR origins at the ink edge for the proof.
                double offset = culture.TextInfo.IsRightToLeft ? Width - box.Width - 4 : 4;
                page.PushTransform(new TranslateTransform(offset - box.X, i * Row + (Row - box.Height) / 2 - box.Y));
                page.DrawDrawing(group);
                page.Pop();
            }
        }
        var bitmap = new RenderTargetBitmap(Width, height, 96, 96, PixelFormats.Pbgra32);
        bitmap.Render(visual);
        var pixels = new byte[4 * Width * height];
        bitmap.CopyPixels(pixels, 4 * Width, 0);
        for (int i = 0; i < SampleCount; i++) CheckPixels(pixels, 4 * Width * Row * i, i);
        var encoder = new PngBitmapEncoder();
        encoder.Frames.Add(BitmapFrame.Create(bitmap));
        using (var target = File.Create(png)) encoder.Save(target);
    }

    const uint Private = 16, SetFont = 0x30, GetFont = 0x31;
    [DllImport("gdi32.dll", CharSet = CharSet.Unicode)]
    static extern int AddFontResourceEx(string file, uint flags, IntPtr reserved);
    [DllImport("gdi32.dll", CharSet = CharSet.Unicode)]
    static extern bool RemoveFontResourceEx(string file, uint flags, IntPtr reserved);
    [DllImport("gdi32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr CreateFont(int height, int width, int angle, int orientation, int weight,
        uint italic, uint underline, uint strike, uint charset, uint precision, uint clip,
        uint quality, uint pitch, string name);
    [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr obj);
    [DllImport("gdi32.dll")] static extern IntPtr SelectObject(IntPtr dc, IntPtr obj);
    [DllImport("gdi32.dll")]
    static extern uint GetFontData(IntPtr dc, uint table, uint offset, [Out] byte[] data, uint length);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr SendMessage(IntPtr wnd, uint message, IntPtr param, IntPtr data);

    // Verify the mapped GDI face byte-for-byte. Style names alone cannot
    // distinguish the tested file from a copy already installed on Windows.
    static void CheckSelection(Gdi.Graphics graphics, IntPtr font, string file)
    {
        var expected = File.ReadAllBytes(file);
        var actual = new byte[expected.Length];
        var dc = graphics.GetHdc();
        var old = SelectObject(dc, font);
        try
        {
            if (old == IntPtr.Zero || old == new IntPtr(-1)
                || GetFontData(dc, 0, 0, null, 0) != expected.Length
                || GetFontData(dc, 0, 0, actual, (uint)actual.Length) != actual.Length)
                throw new Exception("Could not select exact GDI face for " + file);
            for (int j = 0; j < expected.Length; j++)
                if (expected[j] != actual[j]) throw new Exception("GDI chose the wrong face for " + file);
        }
        finally
        {
            if (old != IntPtr.Zero && old != new IntPtr(-1)) SelectObject(dc, old);
            graphics.ReleaseHdc(dc);
        }
    }

    // Exercise an actual Win32 EDIT window via Windows Forms. Unlike WPF, it
    // does not expose individual fallback runs. Keep this result separate.
    public static void Win32(string file, string png, int weight, bool italic, string legacyFamily)
    {
        if (AddFontResourceEx(file, Private, IntPtr.Zero) < 1)
            throw new Exception("Private GDI font registration failed");
        IntPtr font = IntPtr.Zero;
        try
        {
            font = CreateFont(-Size, 0, 0, 0, weight, italic ? 1u : 0u, 0, 0, 1, 4, 0, 4, 0, legacyFamily);
            if (font == IntPtr.Zero) throw new Exception("CreateFont failed for " + legacyFamily);
            using (var page = new Gdi.Bitmap(Width, Row * SampleCount))
            {
                using (var graphics = Gdi.Graphics.FromImage(page))
                {
                    CheckSelection(graphics, font, file);
                    for (int i = 0; i < SampleCount; i++)
                    using (var edit = new Forms.TextBox())
                    {
                        edit.Multiline = true;
                        edit.WordWrap = false;
                        edit.BorderStyle = Forms.BorderStyle.None;
                        edit.BackColor = Gdi.Color.White;
                        edit.ForeColor = Gdi.Color.Black;
                        edit.RightToLeft = Culture(i).TextInfo.IsRightToLeft ? Forms.RightToLeft.Yes : Forms.RightToLeft.No;
                        edit.Size = new Gdi.Size(Width, Row);
                        edit.Text = Samples[i, 1];
                        SendMessage(edit.Handle, SetFont, font, IntPtr.Zero);
                        if (SendMessage(edit.Handle, GetFont, IntPtr.Zero, IntPtr.Zero) != font)
                            throw new Exception("EDIT did not accept the test font");
                        // Native GDI paints RGB but may leave the alpha byte unset.
                        using (var line = new Gdi.Bitmap(Width, Row, Gdi.Imaging.PixelFormat.Format32bppRgb))
                        {
                            edit.DrawToBitmap(line, edit.ClientRectangle);
                            graphics.DrawImageUnscaled(line, 0, Row * i);
                        }
                    }
                }
                var bits = page.LockBits(new Gdi.Rectangle(0, 0, Width, page.Height),
                    Gdi.Imaging.ImageLockMode.ReadOnly, Gdi.Imaging.PixelFormat.Format32bppArgb);
                try
                {
                    var pixels = new byte[4 * Width * Row];
                    for (int i = 0; i < SampleCount; i++)
                    {
                        Marshal.Copy(IntPtr.Add(bits.Scan0, i * bits.Stride * Row), pixels, 0, pixels.Length);
                        CheckPixels(pixels, 0, i);
                    }
                }
                finally { page.UnlockBits(bits); }
                page.Save(png, Gdi.Imaging.ImageFormat.Png);
            }
        }
        finally
        {
            if (font != IntPtr.Zero) DeleteObject(font);
            if (!RemoveFontResourceEx(file, Private, IntPtr.Zero))
                throw new Exception("Could not unregister private font " + file);
        }
    }
}
