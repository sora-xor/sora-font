package org.sora.qa.urdu;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.graphics.*;
import android.os.Bundle;
import android.text.*;
import android.util.TypedValue;
import android.view.View;
import android.widget.TextView;
import java.io.*;
import java.util.Arrays;
import java.util.Locale;

/** A native Android proof. No browser or pre-rendered text. */
public final class Specimen extends Activity {
    static TextPaint paint(Context context, String name, int weight, String lang) {
        Typeface face;
        if (name.startsWith("@")) {
            int id = context.getResources().getIdentifier(name.substring(1), "font", context.getPackageName());
            face = context.getResources().getFont(id);
            if (name.equals("@sora_urdu")) face = Typeface.create(face, weight);
        } else {
            Typeface.Builder builder = new Typeface.Builder(context.getAssets(), name);
            if (weight > 0) builder.setFontVariationSettings("'wght' " + weight);
            face = builder.build();
        }
        if (face == null) throw new AssertionError("Cannot load " + name);
        TextPaint p = new TextPaint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
        p.setTypeface(face);
        p.setTextLocale(Locale.forLanguageTag(lang));
        p.setColor(0xff112642);
        return p;
    }

    static StaticLayout layout(String text, TextPaint paint, int width, boolean pad) {
        return StaticLayout.Builder.obtain(text, 0, text.length(), paint, width)
            .setIncludePad(pad).setTextDirection(TextDirectionHeuristics.RTL).build();
    }

    static TextView text(Context context, TextPaint p, String text, int width, boolean padded) {
        TextView v = new TextView(context);
        v.setText(text);
        v.setTextColor(p.getColor());
        v.setTypeface(p.getTypeface());
        v.setTextLocale(p.getTextLocale());
        v.setTextSize(TypedValue.COMPLEX_UNIT_PX, p.getTextSize());
        if (!padded) v.setIncludeFontPadding(false);
        v.measure(View.MeasureSpec.makeMeasureSpec(width, View.MeasureSpec.EXACTLY),
                  View.MeasureSpec.makeMeasureSpec(0, View.MeasureSpec.UNSPECIFIED));
        v.layout(0, 0, width, v.getMeasuredHeight());
        return v;
    }

    static void save(Instrumentation runner) throws IOException {
        Context context = runner.getTargetContext();
        Bitmap image = Bitmap.createBitmap(1080, 2280, Bitmap.Config.ARGB_8888);
        runner.runOnMainSync(() -> {
            View v = proof(context);
            v.layout(0, 0, image.getWidth(), image.getHeight());
            v.draw(new Canvas(image));
        });
        saveBitmap(context, image, "specimen.png");
        if (Arrays.asList(context.getAssets().list("")).contains("before")) {
            Bitmap comparison = Bitmap.createBitmap(1200, 1700, Bitmap.Config.ARGB_8888);
            runner.runOnMainSync(() -> compare(context, new Canvas(comparison)));
            saveBitmap(context, comparison, "comparison.png");
        }
    }

    private static void saveBitmap(Context context, Bitmap image, String name) throws IOException {
        try (FileOutputStream png = context.openFileOutput(name, 0)) {
            if (!image.compress(Bitmap.CompressFormat.PNG, 100, png)) throw new IOException(name);
        }
        image.recycle();
    }

    /** Align baselines while preserving each TextView's actual measured edges. */
    private static void compare(Context context, Canvas c) {
        c.drawColor(0xfff8f6ee);
        boolean resources = context.getResources().getIdentifier("sora_urdu", "font", context.getPackageName()) != 0;
        boolean oreo = android.os.Build.VERSION.SDK_INT <= 27;
        TextPaint label = paint(context, resources ? "@sora_urdu_medium" : "Sora[wght].ttf", 550, "en");
        label.setTextSize(61);
        c.drawText("Sora Urdu", 64, 110, label);
        label.setTextSize(29);
        label.setColor(0xff186760);
        c.drawText("Android " + android.os.Build.VERSION.RELEASE + "    /    Default TextView    /    " +
                   (resources || oreo ? "100 px" : "ExtraBold at 100 px"), 66, 171, label);
        Paint panel = new Paint();
        String[] names = {"Vowel marks", "Stacked marks", "Italic stress test", "Marks below"};
        String[] samples = {"خُشکی", "اللّٰہِ", "فُّببب", "پٍ"};
        String[] files = {"thin", "medium", "bold_italic", "bold"};
        int[] weights = {100, 500, 700, 700};
        if (resources || oreo) {
            names = new String[]{"Thin · right edge", "Medium · joins", "Bold Italic · spacing", "Bold · joins"};
            samples = new String[]{"پٍ", "مسلسل", "آئیے", "ٹھیک"};
        }
        for (int col = 0; col < 2; col++) {
            boolean old = col == 0;
            int x = old ? 66 : 622;
            label.setColor(old ? 0xff94442e : 0xff186760);
            label.setTextSize(36);
            c.drawText(resources ? (old ? "Variable font" : "Android resources")
                                 : oreo ? (old ? "Earlier variable font" : "Updated variable font")
                                 : (old ? "Earlier font" : "Updated font"), x, 262, label);
            panel.setColor(old ? 0xfff2e6dc : 0xffe0eee6);
            for (int i = 0; i < samples.length; i++) {
                String name = i == 2 ? "Sora-Italic[wght].ttf" : "Sora[wght].ttf";
                if (old) name = "before/" + name;
                else if (resources) name = "@sora_urdu_" + files[i];
                TextPaint p = paint(context, name, resources || oreo ? weights[i] : 800, "ur-PK");
                p.setTextSize(100);
                TextView v = text(context, p, samples[i], 508, true);
                int y = 550 + 338*i - v.getBaseline();
                label.setTextSize(25);
                c.drawText(names[i], x, 324 + 338*i, label);
                c.save();
                c.translate(x, y);
                c.clipRect(0, 0, v.getWidth(), v.getHeight());
                c.drawRect(0, 0, v.getWidth(), v.getHeight(), panel);
                v.draw(c);
                c.restore();
            }
        }
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        setContentView(proof(this));
    }

    static View proof(Context context) {
        final boolean hasStatic;
        try {
            hasStatic = Arrays.asList(context.getAssets().list("")).contains("Sora-Regular.ttf");
        } catch (IOException error) {
            throw new IllegalStateException(error);
        }
        return new View(context) {
            final Paint rule = new Paint();
            final boolean resources = context.getResources().getIdentifier("sora_urdu", "font",
                context.getPackageName()) != 0;
            final TextPaint label = paint(getContext(), resources ? "@sora_urdu_medium" : "Sora[wght].ttf", 500, "en");
            final String[] files = {"Sora[wght].ttf", "Sora[wght].ttf", "Sora[wght].ttf",
                "Sora-Italic[wght].ttf", "Sora-Regular.ttf", "Sora-Bold.otf", "Sora[wght].ttf"};
            final int[] weights = {100, 400, 800, 625, 0, 0, 500};
            final String[] captions = {"Thin   /   100", "Regular   /   400", "ExtraBold   /   800",
                "Italic   /   625", "Regular   /   TTF", "Bold   /   OTF", "Medium   /   500"};
            final String[] text = {"نیلا آسمان", "آئیے، اردو پڑھیں۔", "آئینہ اور آتشیں رنگ",
                "بچے کھیل رہے ہیں۔", "ٹھنڈی ہوا چل رہی ہے۔", "کِتاب، مُحبّت، زندگی", "۰۱۲۳۴۵۶۷۸۹"};
            final StaticLayout[] rows = new StaticLayout[text.length];
            {
                if (resources) {
                    String[] names = {"thin", "regular", "extrabold", "semibold_italic", "regular", "bold", "medium"};
                    for (int i = 0; i < names.length; i++) files[i] = "@sora_urdu_" + names[i];
                    captions[3] = "SemiBold Italic   /   600";
                    files[4] = files[5] = "@sora_urdu";
                    weights[4] = Typeface.NORMAL;
                    weights[5] = Typeface.BOLD;
                    captions[4] = "Regular   /   XML family";
                    captions[5] = "Bold   /   XML family";
                } else if (!hasStatic) {
                    files[4] = files[5] = "Sora[wght].ttf";
                    weights[4] = 375;
                    weights[5] = 700;
                    captions[4] = "Variable   /   375";
                    captions[5] = "Bold   /   700";
                }
                for (int i = 0; i < rows.length; i++) {
                    TextPaint p = paint(getContext(), files[i], weights[i], "ur-PK");
                    p.setTextSize(109);
                    p.setTextSize(Math.min(109, 109 * 920 / p.measureText(text[i])));
                    rows[i] = Specimen.layout(text[i], p, 942, true);
                }
            }

            @Override protected void onDraw(Canvas c) {
                c.drawColor(0xfff8f6ee);
                c.save();
                float scale = Math.min(getWidth()/1080f, getHeight()/2280f);
                c.translate((getWidth()-1080*scale)/2, (getHeight()-2280*scale)/2);
                c.scale(scale, scale);
                label.setTextSize(74);
                c.drawText("Sora Urdu", 62, 154, label);
                label.setColor(0xff186760);
                label.setTextSize(31);
                c.drawText("Android " + android.os.Build.VERSION.RELEASE + "    /    API " +
                           android.os.Build.VERSION.SDK_INT + "    /    Native text", 65, 219, label);
                rule.setColor(0xffb9c8c1);
                rule.setStrokeWidth(2);
                for (int i = 0; i < rows.length; i++) {
                    int y = 291 + i * 274;
                    c.drawLine(62, y, 1018, y, rule);
                    label.setTextSize(30);
                    c.drawText(captions[i], 65, y + 54, label);
                    c.save();
                    c.translate(68, y + 197 - rows[i].getLineBaseline(0));
                    rows[i].draw(c);
                    c.restore();
                }
                label.setColor(0xff112642);
                c.restore();
            }
        };
    }
}
