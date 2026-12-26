package org.sora.qa.burmese;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.graphics.fonts.Font;
import android.graphics.fonts.FontFamily;
import android.graphics.text.PositionedGlyphs;
import android.graphics.text.TextRunShaper;
import android.os.Build;
import android.text.StaticLayout;
import android.text.TextPaint;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.zip.CRC32;

/** Android 16 command-line probe. The host supplies fonts and strings, never glyph positions. */
public final class Probe {
    private static final Map<String, TextPaint> paints = new HashMap<>();
    private static final String repeat = "ကြယ်ရောင်\nကြယ်ရောင်";

    private static void initFonts() throws Exception {
        if (Typeface.DEFAULT != null) return;
        // app_process can lack the zygote's font map. Use Android 16's font test
        // hooks in this VM only. The fallback fixture cannot render any Burmese.
        Font fallback = new Font.Builder(new File("fallback.ttf")).build();
        FontFamily family = new FontFamily.Builder(fallback).build();
        Map<String, FontFamily[]> families =
                Collections.singletonMap("sans-serif", new FontFamily[]{family});
        Map<String, Typeface> types = new HashMap<>();
        Typeface.class.getMethod("initSystemDefaultTypefaces", Map.class, List.class, Map.class)
                .invoke(null, families, Collections.emptyList(), types);
        Typeface.class.getMethod("setSystemFontMap", Map.class).invoke(null, types);
        if (Typeface.DEFAULT == null) throw new AssertionError("Missing process fallback");
        System.out.println("FALLBACK\tLatin-only fixture for this process");
    }

    private static StaticLayout layout(TextPaint paint, int width) {
        return StaticLayout.Builder.obtain(repeat, 0, repeat.length(), paint, width)
                .setIncludePad(false).build();
    }

    private static void measureInk(String key, TextPaint paint, int size) {
        // Leave room beyond the layout box to measure italic overhang and tall marks.
        String text = "ရှူး  သင်္ကြန်  ရွှံ့  စက္ကန့်";
        paint.setTextSize(size);
        StaticLayout layout = StaticLayout.Builder.obtain(text, 0, text.length(), paint, 1800)
                .setIncludePad(false).build();
        if (layout.getLineCount() != 1) throw new AssertionError("Unexpected wrap in " + key);
        int margin = 48;
        int width = (int) Math.ceil(layout.getLineWidth(0)) + 2 * margin;
        int height = layout.getHeight() + 2 * margin;
        Bitmap bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888);
        Canvas target = new Canvas(bitmap);
        target.translate(margin, margin);
        layout.draw(target);
        int[] pixels = new int[width * height];
        bitmap.getPixels(pixels, 0, width, 0, 0, width, height);
        bitmap.recycle();
        int left = width, right = -1, top = height, bottom = -1;
        for (int y = 0; y < height; y++) {
            int row = y * width, x = 0;
            while (x < width && (pixels[row + x] >>> 24) <= 1) x++;
            if (x == width) continue;
            left = Math.min(left, x);
            top = Math.min(top, y);
            bottom = y;
            x = width - 1;
            while ((pixels[row + x] >>> 24) <= 1) x--;
            right = Math.max(right, x);
        }
        if (bottom < 0) throw new AssertionError("No ink for " + key);
        System.out.println("M\t" + key + "\t" + size + "\t" + (left - margin)
                + "\t" + (width - right - 1 - margin) + "\t" + (top - margin)
                + "\t" + (height - bottom - 1 - margin));
    }

    private static void record(String[] fields, List<String> words) {
        String asset = fields[0], key = fields[1];
        Typeface.Builder builder = new Typeface.Builder(asset);
        if (!fields[2].equals("-")) builder.setFontVariationSettings("'wght' " + fields[2]);
        Typeface typeface = builder.build();
        if (typeface == null) throw new AssertionError("Cannot load " + asset);
        TextPaint paint = new TextPaint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
        paint.setTypeface(typeface);
        paint.setTextLocale(Locale.forLanguageTag("my-MM"));
        paint.setColor(0xff14252a);
        paints.put(key, paint);

        paint.setTextSize(100);
        StaticLayout lines = layout(paint, 1100);
        if (lines.getLineCount() != 2) throw new AssertionError("Unexpected wrapping in " + key);
        int step = lines.getLineBaseline(1) - lines.getLineBaseline(0);
        System.out.println("L\t" + key + "\t" + step);
        for (int size : new int[]{12, 14, 16, 18, 20, 24, 32, 40, 48, 72, 100})
            measureInk(key, paint, size);

        long expected = Long.parseLong(fields[3]);
        Set<Integer> checked = new HashSet<>();
        paint.setTextSize(1000);
        for (String word : words) {
            PositionedGlyphs glyphs = TextRunShaper.shapeTextRun(
                    word, 0, word.length(), 0, word.length(), 0, 0, false, paint);
            StringBuilder row = new StringBuilder("S\t" + key + "\t" + word + "\t" + glyphs.getAdvance());
            for (int i = 0; i < glyphs.glyphCount(); i++) {
                Font font = glyphs.getFont(i);
                if (checked.add(font.getSourceIdentifier())) {
                    CRC32 actual = new CRC32();
                    ByteBuffer buffer = font.getBuffer().duplicate();
                    buffer.rewind();
                    actual.update(buffer);
                    if (actual.getValue() != expected)
                        throw new AssertionError("Fallback for " + word + " in " + key + " to " + font.getFile());
                }
                int gid = glyphs.getGlyphId(i);
                if (gid == 0) throw new AssertionError("Missing glyph for " + word + " in " + key);
                row.append('\t').append(gid).append(',').append(glyphs.getGlyphX(i))
                        .append(',').append(glyphs.getGlyphY(i));
            }
            System.out.println(row);
        }
    }

    private static void label(Canvas c, String s, int x, int y, int size, int color) {
        Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
        paint.setTextSize(size);
        paint.setTypeface(Typeface.DEFAULT_BOLD);
        paint.setColor(color);
        c.drawText(s, x, y, paint);
    }

    private static void draw(Canvas c, String s, int x, int baseline, int max, int size, TextPaint p) {
        p.setTextSize(size);
        float width = p.measureText(s);
        if (width > max) p.setTextSize(size * (float) max / width);
        c.drawText(s, x, baseline, p);
    }

    private static void picture() throws Exception {
        boolean pair = paints.containsKey("cmpv400r") && paints.containsKey("allv400r");
        Bitmap image = Bitmap.createBitmap(pair ? 1700 : 850, 1860, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(image);
        c.drawColor(0xfffcfaf7);
        label(c, "Sora   /   Burmese", 34, 59, pair ? 41 : 27, 0xff14252a);
        label(c, "Android " + Build.VERSION.RELEASE + "    •    API " + Build.VERSION.SDK_INT
                + "    •    native text rendering", pair ? 1060 : 340, 56, pair ? 24 : 19, 0xff344e55);
        Paint rule = new Paint();
        rule.setColor(0xffb8c7ca);
        rule.setStrokeWidth(2);
        if (pair) c.drawLine(850, 94, 850, 1834, rule);
        String[] keys = {"v400r", "v800r", "s400r", "o800i", "v700r"};
        String[] descriptions = {"Variable   /   Regular 400", "Variable   /   ExtraBold 800",
                "TTF   /   Regular 400    •    default line spacing", "OTF   /   ExtraBold Italic 800",
                "Variable   /   Bold 700    •    medial signs"};
        for (int i = 0; i < 2; i++) {
            String tag = i == 0 ? "cmp" : "all";
            if (!paints.containsKey(tag + "v400r")) continue;
            int x = 36 + (pair ? 850 * i : 0);
            label(c, i == 0 ? "Compact" : "Multilingual", x, 130, 32, i == 0 ? 0xffbd2532 : 0xff0b6656);
            for (int r = 0; r < keys.length; r++) {
                TextPaint p = paints.get(tag + keys[r]);
                if (p == null) p = paints.get(tag + "v" + keys[r].substring(1));
                int y = 170 + 275 * r;
                c.drawLine(x, y, x + 770, y, rule);
                String desc = paints.containsKey(tag + keys[r]) ? descriptions[r]
                        : descriptions[r].replace("TTF", "Variable").replace("OTF", "Variable");
                label(c, desc, x, y + 43, 24, 0xff346674);
                if (r == 2) {
                    p.setTextSize(56);
                    c.save();
                    c.translate(x, y + 54);
                    layout(p, 400).draw(c);
                    c.restore();
                    draw(c, "အင်္ဂါ  ကြည့်ပါ", x + 402, y + 139, 361, 52, p);
                    draw(c, "ပေါ်ရှိ  အပေါ်စီး", x + 402, y + 226, 361, 52, p);
                } else if (r == 4) {
                    draw(c, "ငြှိမ်း   မြှိုက်   ဘဲမြှီး", x, y + 133, 750, 68, p);
                    draw(c, "ရွှဲ   ရွှံ့   ရွှင်   ရှု   ရှူး   ရှူ", x, y + 238, 750, 68, p);
                    draw(c, "ကြည့်ရှု   ရွှေ   မွှား   ကြည့်ရှူး", x, y + 339, 750, 68, p);
                } else {
                    draw(c, "ပေါ်ရှိ   ခေါ်ခြင်း   အပေါ်စီး", x, y + 130, 753, 72, p);
                    draw(c, "ထည့်ပါ   ကြံ   အင်္ဂါ   သင်္ဂြိုလ်", x, y + 227, 763, 64, p);
                }
            }
            c.drawLine(x, 1660, x + 770, 1660, rule);
            label(c, "Variable   /   Regular 400    •    dot below NA", x, 1703, 24, 0xff346674);
            draw(c, "စက္ကန့်၂   အမိန့်ညွှန်ကြားချက်", x, 1801, 756, 65, paints.get(tag + "v400r"));
        }
        try (FileOutputStream stream = new FileOutputStream("android.png")) {
            if (!image.compress(Bitmap.CompressFormat.PNG, 100, stream))
                throw new AssertionError("PNG encoding failed");
        }
    }

    public static void main(String[] args) {
        try {
            System.out.println("SDK\t" + Build.VERSION.SDK_INT + "\t" + Build.FINGERPRINT);
            initFonts();
            List<String> words = Files.readAllLines(Paths.get("words.txt"));
            for (String line : Files.readAllLines(Paths.get("manifest.tsv")))
                record(line.split("\t"), words);
            picture();
            System.out.println("END\t" + paints.size() + "\t" + words.size());
        } catch (Throwable error) {
            error.printStackTrace(System.err);
            System.exit(2);
        }
    }
}
