// Run with check_thaana_android.py on a local Android 16 emulator.
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.graphics.fonts.Font;
import android.graphics.fonts.FontFamily;
import android.graphics.text.PositionedGlyphs;
import android.graphics.text.TextRunShaper;
import android.os.Build;
import android.text.Layout;
import android.text.StaticLayout;
import android.text.TextDirectionHeuristics;
import android.text.TextPaint;

import java.io.File;
import java.io.FileOutputStream;
import java.io.PrintWriter;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.security.MessageDigest;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

public final class DivehiProbe {
    // app_process on Android 16 may lack the Zygote's font map. Initialize only
    // this VM with a distinct fallback, and check the source of every glyph.
    private static void initFonts() throws Exception {
        if (Typeface.DEFAULT != null) return;
        Font font = new Font.Builder(new File("ascii.ttf")).build();
        FontFamily family = new FontFamily.Builder(font).build();
        Map<String, FontFamily[]> families = Collections.singletonMap("sans-serif", new FontFamily[]{family});
        Map<String, Typeface> types = new HashMap<>();
        Typeface.class.getMethod("initSystemDefaultTypefaces", Map.class, List.class, Map.class)
                .invoke(null, families, Collections.emptyList(), types);
        Typeface.class.getMethod("setSystemFontMap", Map.class).invoke(null, types);
    }

    private static String digest(Font font) throws Exception {
        MessageDigest sha = MessageDigest.getInstance("SHA-256");
        ByteBuffer data = font.getBuffer().duplicate();
        data.rewind();
        sha.update(data);
        StringBuilder hex = new StringBuilder();
        for (byte b : sha.digest()) hex.append(String.format(Locale.ROOT, "%02x", b & 255));
        return hex.toString();
    }

    // Rasterize the base and all eleven vowel/sukun combinations in each
    // size. A lost or indistinguishable mark makes two bitmaps identical.
    private static int raster(TextPaint paint, List<String> samples) {
        Bitmap tile = Bitmap.createBitmap(48, 48, Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(tile);
        int[] pixels = new int[48 * 48];
        int count = 0;
        for (int size : new int[]{12, 16, 24}) {
            paint.setTextSize(size);
            char base = 0;
            Set<Integer> shapes = new HashSet<>();
            for (String sample : samples) {
                if (sample.length() != 2) continue;
                if (base != sample.charAt(0)) {
                    base = sample.charAt(0);
                    shapes.clear();
                    shapes.add(drawTile(tile, canvas, paint, sample.substring(0, 1), pixels));
                }
                if (!shapes.add(drawTile(tile, canvas, paint, sample, pixels)))
                    throw new AssertionError("Lost mark in " + sample + " at " + size + " px");
                count++;
            }
        }
        tile.recycle();
        return count;
    }

    private static int drawTile(Bitmap tile, Canvas canvas, Paint paint, String s, int[] pixels) {
        canvas.drawColor(Color.WHITE);
        canvas.drawTextRun(s, 0, s.length(), 0, s.length(), 10, 30, true, paint);
        tile.getPixels(pixels, 0, 48, 0, 0, 48, 48);
        for (int i = 0; i < 48; i++) {
            if (pixels[i] != Color.WHITE || pixels[47 * 48 + i] != Color.WHITE
                    || pixels[i * 48] != Color.WHITE || pixels[i * 48 + 47] != Color.WHITE)
                throw new AssertionError("Clipped tile for " + s);
        }
        return java.util.Arrays.hashCode(pixels);
    }

    // Exercise paragraph layout as well as the explicit RTL shaping above.
    // Use a generous width so that only the intentional newline breaks the run.
    private static void paragraph(TextPaint paint) {
        String text = "ދިވެހި ބަސް · Sora 2026 · މާލެ\nޤޫ ފޭ ޕޫ ތި ތީ ވެ ހަ ރާއްޖެ";
        int latin = text.indexOf("Sora"), end = text.indexOf("މާލެ");
        for (int size : new int[]{12, 16, 24}) {
            paint.setTextSize(size);
            StaticLayout layout = StaticLayout.Builder.obtain(text, 0, text.length(), paint, 640)
                    .setTextDirection(TextDirectionHeuristics.FIRSTSTRONG_RTL)
                    .setAlignment(Layout.Alignment.ALIGN_NORMAL).setIncludePad(false).build();
            if (layout.getLineCount() != 2 || layout.getParagraphDirection(0) != -1
                    || layout.getParagraphDirection(1) != -1
                    || !layout.isRtlCharAt(0) || layout.isRtlCharAt(latin) || !layout.isRtlCharAt(end)
                    || layout.getPrimaryHorizontal(0) <= layout.getPrimaryHorizontal(latin + 2)
                    || layout.getPrimaryHorizontal(latin + 1) >= layout.getPrimaryHorizontal(latin + 2)
                    || layout.getPrimaryHorizontal(latin + 1) <= layout.getPrimaryHorizontal(end))
                throw new AssertionError("Mixed paragraph order at " + size + " px");
            int width = layout.getWidth() + 16, height = layout.getHeight() + 16;
            Bitmap page = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888);
            Canvas canvas = new Canvas(page);
            canvas.translate(8, 8);
            layout.draw(canvas);
            int[] row = new int[width];
            int first = height, last = -1, split = 8 + layout.getLineTop(1);
            boolean gap = false;
            for (int y = 0; y < height; y++) {
                page.getPixels(row, 0, width, 0, y, width, 1);
                boolean ink = false;
                for (int pixel : row) if (Color.alpha(pixel) > 0) { ink = true; break; }
                if (ink) {
                    first = Math.min(first, y);
                    last = y;
                } else if (Math.abs(y - split) <= 1) gap = true;
            }
            page.recycle();
            if (first < 8 || first >= split || last < split || last >= height - 8 || !gap)
                throw new AssertionError("Mixed paragraph ink or line spacing at " + size + " px");
        }
    }

    private static void proof(Canvas canvas, TextPaint paint, int row, String name) {
        int baseline = 106 + row * 108;
        paint.setTextSize(21);
        paint.setColor(0xffab1625);
        canvas.drawText(name, 28, baseline, paint);
        paint.setColor(0xff202020);
        for (int size : new int[]{12, 16, 24, 46}) {
            int x = size == 12 ? 280 : size == 16 ? 420 : size == 24 ? 600 : 850;
            String s = size == 46 ? "ދިވެހި ރާއްޖެ، މާލެ؟" : "ދިވެހި ބަސް މާލެ";
            paint.setTextSize(size);
            canvas.drawTextRun(s, 0, s.length(), 0, s.length(), x, baseline, true, paint);
        }
    }

    public static void main(String[] args) throws Exception {
        initFonts();
        System.out.println("Android " + Build.VERSION.RELEASE + " API " + Build.VERSION.SDK_INT + " " + Build.FINGERPRINT);
        List<String> samples = Files.readAllLines(Paths.get("samples"));
        List<String> faces = Files.readAllLines(Paths.get("faces"));
        Bitmap proof = Bitmap.createBitmap(1350, 800, Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(proof);
        canvas.drawColor(0xfffaf9f6);
        int rasters = 0;
        try (PrintWriter out = new PrintWriter("positions.tsv", "UTF-8")) {
            for (String face : faces) {
                String[] parts = face.split("\t");
                String key = parts[0];
                Typeface.Builder builder = new Typeface.Builder(parts[1]);
                if (!parts[2].equals("-")) builder.setFontVariationSettings("'wght' " + parts[2]);
                Typeface type = builder.build();
                if (type == null) throw new AssertionError("Cannot open " + key);
                TextPaint paint = new TextPaint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
                paint.setTypeface(type);
                paint.setTextLocale(Locale.forLanguageTag("dv-MV"));
                paint.setTextSize(1000);
                paint.setLinearText(true);
                Set<Integer> checked = new HashSet<>();
                for (String s : samples) {
                    PositionedGlyphs run = TextRunShaper.shapeTextRun(s, 0, s.length(), 0, s.length(), 0, 0, true, paint);
                    StringBuilder row = new StringBuilder(key).append('\t').append(s).append('\t').append(run.getAdvance());
                    for (int i = 0; i < run.glyphCount(); i++) {
                        Font f = run.getFont(i);
                        if (checked.add(f.getSourceIdentifier()) && !digest(f).equals(parts[3]))
                            throw new AssertionError("Fallback in " + key + " for " + s);
                        if (run.getGlyphId(i) == 0 || run.getFakeBold(i) || run.getFakeItalic(i))
                            throw new AssertionError("Missing glyph or synthetic style in " + key + " for " + s);
                        row.append('\t').append(run.getGlyphId(i)).append(',').append(run.getGlyphX(i))
                                .append(',').append(-run.getGlyphY(i));
                    }
                    out.println(row);
                }
                paint.setLinearText(false);
                try {
                    rasters += raster(paint, samples);
                    paragraph(paint);
                } catch (AssertionError e) {
                    throw new AssertionError(key, e);
                }
                int row = Integer.parseInt(parts[4]);
                if (row >= 0) proof(canvas, paint, row, key);
            }
        }
        try (FileOutputStream file = new FileOutputStream("proof.png")) {
            if (!proof.compress(Bitmap.CompressFormat.PNG, 100, file)) throw new AssertionError("PNG encoding failed");
        }
        System.out.println("PASS " + faces.size() + " instances, " + rasters + " marked bitmaps, "
                + 3 * faces.size() + " mixed paragraphs");
    }
}
