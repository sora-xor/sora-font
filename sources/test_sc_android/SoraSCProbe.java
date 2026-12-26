// Run with sources/test_sc_android.py on a local Android 16 emulator.
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.graphics.fonts.Font;
import android.graphics.fonts.FontFamily;
import android.graphics.fonts.FontVariationAxis;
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
import java.security.MessageDigest;
import java.text.Normalizer;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

public final class SoraSCProbe {
    private static final int[] WEIGHTS = {100, 200, 300, 400, 500, 550, 600, 700, 800};
    private static final String MIXED = "Sora 山中日出  风轻云淡";
    private static final String PINYIN = "读写汉字，今天是个好日子。  nǚ  lǜ  Ǎ Ě Ǐ Ǒ Ǔ Ǚ  𬣣𰃮𳑯";
    private static final String CURRENCY = "价格 ￥123.45   你好，世界！  ₺₽₸₮₴₹₩₿";
    private final Map<Integer, String> hashes = new HashMap<>();
    private final TextPaint paint = new TextPaint(
            Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG | Paint.LINEAR_TEXT_FLAG);
    private final String expected;
    private float em;

    private SoraSCProbe(String expected) {
        this.expected = expected;
        paint.setTextLocale(Locale.SIMPLIFIED_CHINESE);
        paint.setColor(0xff162135);
    }

    private static void check(boolean ok, String message) {
        if (!ok) throw new AssertionError(message);
    }

    // Standalone app_process may lack the system font map normally inherited from Zygote.
    // Use Android 16's test hooks to initialize this VM alone. Shaping rejects fallback.
    private static void initTypeface() throws Exception {
        if (Typeface.DEFAULT != null) return;
        Font font = new Font.Builder(new File("ascii.ttf")).build();
        FontFamily family = new FontFamily.Builder(font).build();
        Map<String, FontFamily[]> families = Collections.singletonMap("sans-serif", new FontFamily[]{family});
        Map<String, Typeface> types = new HashMap<>();
        Typeface.class.getMethod("initSystemDefaultTypefaces", Map.class, List.class, Map.class)
                .invoke(null, families, Collections.emptyList(), types);
        Typeface.class.getMethod("setSystemFontMap", Map.class).invoke(null, types);
        check(Typeface.DEFAULT != null, "Missing process font map");
        System.out.println("Using a process-local ASCII fallback");
    }

    private String hash(Font source) throws Exception {
        int id = source.getSourceIdentifier();
        if (!hashes.containsKey(id)) {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            ByteBuffer bytes = source.getBuffer().duplicate();
            bytes.rewind();
            digest.update(bytes);
            StringBuilder hex = new StringBuilder();
            for (byte b : digest.digest()) hex.append(String.format(Locale.US, "%02x", b & 255));
            hashes.put(id, hex.toString());
        }
        return hashes.get(id);
    }

    private PositionedGlyphs shape(String text) throws Exception {
        PositionedGlyphs run = TextRunShaper.shapeTextRun(
                text, 0, text.length(), 0, text.length(), 0, 0, false, paint);
        check(run.glyphCount() > 0, "Empty run");
        for (int i = 0; i < run.glyphCount(); i++) {
            if (run.getGlyphId(i) == 0 || !hash(run.getFont(i)).equals(expected))
                throw new AssertionError("Missing glyph or fallback at " + i + " in " + text);
            check(!run.getFakeBold(i) && !run.getFakeItalic(i), "Synthetic style");
        }
        return run;
    }

    private static void same(PositionedGlyphs a, PositionedGlyphs b, String label) {
        check(a.glyphCount() == b.glyphCount() && Math.abs(a.getAdvance() - b.getAdvance()) < .01, label);
        for (int i = 0; i < a.glyphCount(); i++) {
            check(a.getGlyphId(i) == b.getGlyphId(i)
                    && Math.abs(a.getGlyphX(i) - b.getGlyphX(i)) < .01
                    && Math.abs(a.getGlyphY(i) - b.getGlyphY(i)) < .01, label);
        }
    }

    private void coverage() throws Exception {
        RectF box = new RectF();
        int han = 0, other = 0;
        for (String text : Files.readAllLines(Paths.get("han"))) {
            int count = text.codePointCount(0, text.length());
            PositionedGlyphs run = shape(text);
            check(run.glyphCount() == count && Math.abs(run.getAdvance() - count * em) < .02,
                    "Unexpected Han count or width in " + text);
            for (int i = 0; i < count; i++) {
                int gid = run.getGlyphId(i);
                float width = run.getFont(i).getGlyphBounds(gid, paint, box);
                if (box.isEmpty() || Math.abs(width - paint.getTextSize()) > .1)
                    throw new AssertionError("Bad outline or advance for glyph " + gid);
            }
            han += count;
        }
        for (String text : Files.readAllLines(Paths.get("gbk-other"))) {
            shape(text);
            other += text.codePointCount(0, text.length());
        }
        System.out.println("  Han " + han + ", additional GBK characters " + other);
    }

    private void pinyin() throws Exception {
        for (char base : "aeiouüêmnAEIOUÜÊMN".toCharArray()) {
            for (char mark : "\u0304\u0301\u030c\u0300".toCharArray()) {
                String raw = "" + base + mark;
                PositionedGlyphs nfc = shape(Normalizer.normalize(raw, Normalizer.Form.NFC));
                same(nfc, shape(Normalizer.normalize(raw, Normalizer.Form.NFD)), raw);
                check(Math.abs(nfc.getAdvance() - shape("" + base).getAdvance()) < .1, raw);
                if ("mnMN".indexOf(base) < 0) check(nfc.glyphCount() == 1, "Uncomposed vowel " + raw);
            }
        }
    }

    private void punctuation() throws Exception {
        String text = "汉字“蓝天”‘云’·……——《早上好》！你好，世界。";
        PositionedGlyphs run = shape(text);
        check(run.glyphCount() == text.length(), "Punctuation count");
        check(Math.abs(run.getAdvance() - text.length() * em) < .02, "Punctuation width");
        for (int i = 0; i < run.glyphCount(); i++)
            check(Math.abs(run.getGlyphX(i) - i * em) < .02, "Punctuation position " + i);
        PositionedGlyphs normal = shape("Sora123"), full = shape("Ｓｏｒａ１２３");
        paint.setFontFeatureSettings("'fwid' 1");
        same(shape("Sora123"), full, "fwid");
        paint.setFontFeatureSettings("'hwid' 1");
        same(shape("Ｓｏｒａ１２３"), normal, "hwid");
        paint.setFontFeatureSettings(null);
    }

    private long draw(Canvas page, int row, boolean italic) {
        int x = italic ? 872 : 32, y = 60 + row * 132;
        paint.setTextSize(48);
        page.drawText(WEIGHTS[row] + "  " + MIXED, x, y, paint);
        paint.setTextSize(24);
        page.drawText(PINYIN, x, y + 41, paint);
        page.drawText(CURRENCY, x, y + 75, paint);

        // Measure only the shared text so a change of label cannot hide a frozen axis.
        Bitmap sample = Bitmap.createBitmap(800, 100, Bitmap.Config.ARGB_8888);
        paint.setTextSize(48);
        new Canvas(sample).drawText(MIXED, 16, 65, paint);
        int[] pixels = new int[800 * 100];
        sample.getPixels(pixels, 0, 800, 0, 0, 800, 100);
        sample.recycle();
        long alpha = 0;
        for (int pixel : pixels) alpha += pixel >>> 24;
        return alpha / 255;
    }

    private void exercise(Canvas page, boolean italic) throws Exception {
        File file = new File(italic ? "italic.ttf" : "upright.ttf");
        long previous = 0;
        for (int row = 0; row < WEIGHTS.length; row++) {
            int weight = WEIGHTS[row];
            System.out.println(file + "  wght=" + weight);
            Typeface face = new Typeface.Builder(file).setFontVariationSettings("'wght' " + weight).build();
            check(face != null && face.isItalic() == italic && face.getWeight() == weight, "Typeface style");
            paint.setTypeface(face);
            paint.setTextSize(100);
            // Android can quantize 100 px to 99.99609375 px. Use the measured em for long runs.
            em = shape("中").getAdvance();
            check(Math.abs(em - paint.getTextSize()) < .01, "Expected an ideographic em");
            FontVariationAxis[] axes = shape(MIXED).getFont(0).getAxes();
            check(axes != null && axes.length == 1 && axes[0].getTag().equals("wght")
                    && axes[0].getStyleValue() == weight, "Incorrect variation settings");
            shape(PINYIN);
            shape(CURRENCY);
            if (weight == 100 || weight == 400 || weight == 800) coverage();
            pinyin();
            punctuation();
            String lines = MIXED + "\n" + MIXED;
            StaticLayout layout = StaticLayout.Builder.obtain(lines, 0, lines.length(), paint, 2500)
                    .setIncludePad(false).build();
            int spacing = layout.getLineBaseline(1) - layout.getLineBaseline(0);
            long ink = draw(page, row, italic);
            check(ink > previous, "Ink did not increase");
            previous = ink;
            System.out.println("  Ink " + ink + " px, baseline spacing " + spacing + " px");
        }
    }

    public static void main(String[] args) throws Exception {
        System.out.println("Android " + Build.VERSION.RELEASE + " API " + Build.VERSION.SDK_INT + " " + Build.FINGERPRINT);
        initTypeface();
        Bitmap image = Bitmap.createBitmap(1720, 1260, Bitmap.Config.ARGB_8888);
        Canvas page = new Canvas(image);
        page.drawColor(0xffffffff);
        new SoraSCProbe(args[0]).exercise(page, false);
        new SoraSCProbe(args[1]).exercise(page, true);
        try (FileOutputStream stream = new FileOutputStream("proof.png")) {
            check(image.compress(Bitmap.CompressFormat.PNG, 100, stream), "PNG export failed");
        }
        System.out.println("PASS");
    }
}
