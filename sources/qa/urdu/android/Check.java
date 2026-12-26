package org.sora.qa.urdu;

import android.app.Instrumentation;
import android.graphics.*;
import android.graphics.fonts.Font;
import android.graphics.text.*;
import android.os.Bundle;
import android.text.*;
import android.widget.TextView;
import java.io.*;
import java.nio.ByteBuffer;
import java.util.*;
import java.util.zip.CRC32;

/** Inspect the APK's own fonts using Android's text shaper and rasterizer. */
public final class Check extends Instrumentation {
    private final Map<Integer, Long> sources = new HashMap<>();
    private final Map<Integer, Sheets> sheets = new HashMap<>();
    private PrintWriter out;
    private boolean viewsOnly;

    @Override public void onCreate(Bundle options) {
        super.onCreate(options);
        viewsOnly = options != null && "true".equals(options.getString("viewsOnly"));
        start();
    }

    @Override public void onStart() {
        Bundle result = new Bundle();
        try (PrintWriter report = new PrintWriter(new File(getTargetContext().getFilesDir(), "report.tsv"), "UTF-8");
             BufferedReader in = new BufferedReader(new InputStreamReader(
                 getTargetContext().getAssets().open("cases.tsv"), "UTF-8"))) {
            out = report;
            out.println("Android\t" + android.os.Build.VERSION.RELEASE + "\t" + android.os.Build.VERSION.SDK_INT);
            String line;
            TextPaint paint = null;
            long expected = 0;
            while ((line = in.readLine()) != null) {
                String[] f = line.split("\t");
                if (f[0].equals("font")) {
                    out.flush();
                    expected = Long.parseLong(f[3]);
                    paint = Specimen.paint(getTargetContext(), f[1], Integer.parseInt(f[2]), "ur-PK");
                    paint.setTextSize(100);
                    Paint.FontMetrics m = paint.getFontMetrics();
                    out.println(line + "\t" + m.top + "\t" + m.ascent + "\t" + m.descent + "\t" + m.bottom);
                } else if (f[0].equals("layout")) {
                    testSize(paint, f[1], f[2].replace("\\n", "\n"), Integer.parseInt(f[3]), f[4].equals("scan"));
                } else if (!viewsOnly) {
                    shape(paint, line, f, expected);
                }
            }
            for (Sheets pair : sheets.values()) pair.recycle();
            Specimen.save(this);
            out.println("END");
            out.flush();
            if (out.checkError()) throw new IOException("Cannot write report");
            result.putString("result", "complete");
            finish(-1, result);
        } catch (Throwable t) {
            StringWriter error = new StringWriter();
            t.printStackTrace(new PrintWriter(error));
            result.putString("error", error.toString());
            finish(2, result);
        }
    }

    private void shape(TextPaint paint, String line, String[] f, long expected) {
        paint.setTextLocale(Locale.forLanguageTag(f[0]));
        paint.setFontFeatureSettings(f[1].equals("tnum") ? "'tnum' 1" : null);
        paint.setTextSize(1000);
        String s = f[2];
        if (android.os.Build.VERSION.SDK_INT < 31) {
            // Earlier versions expose the shaped RTL advance but not glyph IDs.
            float width = paint.getRunAdvance(s, 0, s.length(), 0, s.length(), true, s.length());
            out.println("advance\t" + line + "\t" + width);
            return;
        }
        GlyphReport.write(paint, s, line, expected, sources, out);
    }

    // Keep references to newer font classes out of the legacy execution path.
    private static final class GlyphReport {
        static void write(TextPaint paint, String s, String line, long expected,
                          Map<Integer, Long> sources, PrintWriter out) {
            PositionedGlyphs glyphs = TextRunShaper.shapeTextRun(s, 0, s.length(), 0, s.length(), 0, 0, true, paint);
            StringBuilder row = new StringBuilder("shape\t").append(line).append("\t").append(glyphs.getAdvance());
            for (int i = 0; i < glyphs.glyphCount(); i++) {
                Font src = glyphs.getFont(i);
                int id = src.getSourceIdentifier();
                if (!sources.containsKey(id)) {
                    CRC32 hash = new CRC32();
                    ByteBuffer buf = src.getBuffer().duplicate();
                    buf.rewind();
                    hash.update(buf);
                    sources.put(id, hash.getValue());
                }
                if (sources.get(id) != expected || glyphs.getGlyphId(i) == 0)
                    out.println("fallback\t" + line + "\t" + src.getFile() + "\t" + glyphs.getGlyphId(i));
                row.append("\t").append(glyphs.getGlyphId(i)).append(",")
                   .append(glyphs.getGlyphX(i)).append(",").append(glyphs.getGlyphY(i));
            }
            out.println(row);
        }
    }

    private void testSize(TextPaint paint, String label, String text, int size, boolean scan) {
        Sheets pair = sheets.computeIfAbsent(size, Sheets::new);
        paint.setTextSize(size);
        int lines = text.indexOf('\n') < 0 ? 1 : 2;
        for (boolean padded : new boolean[]{true, false}) {
            String key = label + "\t" + size + "\t" + (padded ? "default" : "noPad");
            // Use the unmodified TextView defaults first. The second pass
            // disables font padding without touching the line height.
            TextView[] view = new TextView[1];
            Throwable[] error = new Throwable[1];
            runOnMainSync(() -> {
                try {
                    TextView v = Specimen.text(getTargetContext(), paint, text, pair.width, padded);
                    pair.actual.eraseColor(Color.TRANSPARENT);
                    Canvas target = new Canvas(pair.actual);
                    target.translate(pair.border, pair.border);
                    target.clipRect(0, 0, v.getWidth(), v.getHeight());
                    v.draw(target);
                    view[0] = v;
                } catch (Throwable t) {
                    error[0] = t;
                }
            });
            if (error[0] != null) throw new AssertionError(key, error[0]);
            TextView v = view[0];
            if (v.getLineCount() != lines || v.getIncludeFontPadding() != padded) throw new AssertionError(key);
            // Give the same glyphs room outside the view on every side.
            // Any clipped antialiased pixel changes the bitmap comparison.
            pair.drawLayout(v.getLayout(), v.getTotalPaddingLeft(), v.getTotalPaddingTop());
            boolean match = pair.actual.sameAs(pair.reference);
            out.println("view\t" + key + "\t" + match);
            if (!match) out.println("loss\t" + key + "\t" + pair.margins(v.getHeight()));
            if (scan && !viewsOnly) {
                StaticLayout layout = Specimen.layout(text, paint, pair.width, padded);
                if (layout.getLineCount() != 2) throw new AssertionError("Wrapped " + key);
                pair.drawLayout(layout, 0, 0);
                int step = layout.getLineBaseline(1) - layout.getLineBaseline(0);
                out.println("clip\t" + key + "\t" + step + "\t" + pair.margins(layout.getHeight()));
            }
        }
    }

    /** Reuse two bitmaps per pixel size, scanning only representative samples. */
    private static final class Sheets {
        final int width, border;
        final Bitmap actual, reference;
        int[] pixels;

        Sheets(int size) {
            width = 5 * size;
            border = size;
            actual = Bitmap.createBitmap(width + 2*border, 8*size, Bitmap.Config.ARGB_8888);
            reference = Bitmap.createBitmap(actual.getWidth(), actual.getHeight(), Bitmap.Config.ARGB_8888);
        }

        void drawLayout(Layout layout, int x, int y) {
            if (layout.getHeight()+y+2*border > reference.getHeight()) throw new AssertionError("Layout too tall");
            reference.eraseColor(Color.TRANSPARENT);
            Canvas c = new Canvas(reference);
            c.translate(border+x, border+y);
            layout.draw(c);
        }

        String margins(int height) {
            int stride = reference.getWidth(), rows = reference.getHeight();
            if (pixels == null) pixels = new int[stride * rows];
            reference.getPixels(pixels, 0, stride, 0, 0, stride, rows);
            int top = rows, bottom = -1, left = stride, right = -1;
            for (int i = 0; i < pixels.length; i++) if ((pixels[i] >>> 24) != 0) {
                int x = i % stride, y = i / stride;
                top = Math.min(top, y); bottom = Math.max(bottom, y);
                left = Math.min(left, x); right = Math.max(right, x);
            }
            if (bottom < 0) throw new AssertionError("Missing ink");
            return (top-border) + "\t" + (height+border-1-bottom) + "\t" + (left-border)
                + "\t" + (width+border-1-right);
        }

        void recycle() {
            actual.recycle();
            reference.recycle();
        }
    }
}
