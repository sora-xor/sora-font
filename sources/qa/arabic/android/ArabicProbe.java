package org.sora.qa.arabic;

import android.graphics.Bitmap;
import android.graphics.Canvas;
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
import android.text.TextShaper;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.security.MessageDigest;
import java.util.*;

/** Android 16 / API 36 text probe for the Sora Arabic release. No app installation. */
public final class ArabicProbe {
    static final Map<String,TextPaint> samples = new HashMap<>();
    static final Set<Integer> checked = new HashSet<>();
    static String digest, key;
    static int runs, glyphCount, mixed, mixedRuns;
    static boolean divehi;

    // Standalone app_process may not inherit the Android zygote font map.
    // Initialize it locally with an ASCII-only control family for this process.
    static void init() throws Exception {
        if (Typeface.DEFAULT != null) return;
        Font f = new Font.Builder(new File("control.ttf")).build();
        FontFamily family = new FontFamily.Builder(f).build();
        Map<String,FontFamily[]> families = Collections.singletonMap("sans-serif", new FontFamily[]{family});
        Map<String,Typeface> types = new HashMap<>();
        Typeface.class.getMethod("initSystemDefaultTypefaces",Map.class,List.class,Map.class)
                .invoke(null,families,Collections.emptyList(),types);
        Typeface.class.getMethod("setSystemFontMap",Map.class).invoke(null,types);
        if (Typeface.DEFAULT == null) throw new AssertionError("Android Typeface initialization failed");
    }

    // Match each glyph's source to the precise host file, independent of family name.
    static void check(PositionedGlyphs g, String word) {
        if (g.glyphCount() == 0 || g.getAdvance() <= 0) throw new AssertionError("Empty "+word);
        for(int i=0; i<g.glyphCount(); ++i) {
            Font f = g.getFont(i);
            if (checked.add(f.getSourceIdentifier())) {
                try {
                    MessageDigest sha = MessageDigest.getInstance("SHA-256");
                    ByteBuffer data = f.getBuffer().duplicate();
                    data.rewind();
                    sha.update(data);
                    StringBuilder hex = new StringBuilder();
                    for(byte b : sha.digest()) hex.append(String.format(Locale.ROOT,"%02x",b & 255));
                    if(!hex.toString().equals(digest)) throw new AssertionError("Fallback "+word+" "+f.getFile());
                } catch(Exception e) { throw new RuntimeException(e); }
            }
            if (g.getGlyphId(i)==0 || g.getFakeBold(i) || g.getFakeItalic(i))
                throw new AssertionError("Missing or synthetic glyph in "+key+" "+word);
            ++glyphCount;
        }
    }

    static void run(String[] fields,List<String> words) {
        key=fields[1]; digest=fields[3]; checked.clear();
        Typeface.Builder builder=new Typeface.Builder(fields[0]);
        if (!fields[2].equals("-")) builder.setFontVariationSettings("'wght' "+fields[2]);
        Typeface type=builder.build();
        if(type==null) throw new AssertionError("Cannot load "+fields[0]);
        TextPaint p=new TextPaint(Paint.ANTI_ALIAS_FLAG|Paint.SUBPIXEL_TEXT_FLAG);
        p.setTypeface(type);
        p.setColor(0xff192129);
        p.setTextSize(1000);
        samples.put(key,p);
        System.out.println("FACE\t"+key+"\t"+fields[0]+"\t"+digest);
        for(String line:words) {
            String[] s=line.split("\t");
            String locale=s[0],direction=s[1],feature=s[2],text=s[3];
            p.setTextLocale(Locale.forLanguageTag(locale));
            p.setFontFeatureSettings(feature.equals("tnum")?"'tnum' 1":feature.equals("noliga")?"'liga' 0":null);
            if(direction.equals("mix")) {
                final int[] count={0};
                TextShaper.shapeText(text,0,text.length(),TextDirectionHeuristics.FIRSTSTRONG_LTR,p,
                        (start,n,g,paint)->{
                            check(g,text);
                            count[0]+=n;
                            mixedRuns++;
                            System.out.println("M\t"+key+"\t"+text+"\t"+start+"\t"+n+"\t"+g.glyphCount()+"\t"+g.getAdvance());
                        });
                if(count[0]!=text.length())throw new AssertionError("Unshaped mixed text "+text);
                mixed++;
                continue;
            }
            PositionedGlyphs g=TextRunShaper.shapeTextRun(text,0,text.length(),0,text.length(),0,0,
                    direction.equals("rtl"),p);
            check(g,text);
            StringBuilder out=new StringBuilder("S\t"+key+"\t"+line+"\t"+g.getAdvance());
            for(int i=0;i<g.glyphCount();i++) out.append('\t').append(g.getGlyphId(i)).append(',')
                    .append(g.getGlyphX(i)).append(',').append(g.getGlyphY(i));
            System.out.println(out);
            runs++;
        }
        p.setTextLocale(Locale.forLanguageTag("ar"));
        p.setFontFeatureSettings(null);
        for(int size:new int[]{16,32,64}) {
            p.setTextSize(size);
            int joined=spans(p,"ببببب"), separate=spans(p,"ب‌ب‌ب‌ب‌ب");
            System.out.println("RASTER\t"+key+"\t"+size+"\t"+joined+"\t"+separate);
        }
    }

    static StaticLayout layout(String s,TextPaint p,int w) {
        return StaticLayout.Builder.obtain(s,0,s.length(),p,w)
                .setTextDirection(TextDirectionHeuristics.FIRSTSTRONG_LTR)
                .setAlignment(Layout.Alignment.ALIGN_CENTER).setIncludePad(true).build();
    }

    static int spans(TextPaint p,String s) {
        final int w=460,h=164;
        Bitmap image=Bitmap.createBitmap(w,h,Bitmap.Config.ARGB_8888);
        Canvas c=new Canvas(image);
        StaticLayout render=layout(s,p,w);
        if(render.getLineCount()!=1)throw new AssertionError("Raster wrapped");
        render.draw(c);
        int[] pixels=new int[w*h];
        image.getPixels(pixels,0,w,0,0,w,h);
        image.recycle();
        int spans=0;
        boolean before=false;
        for(int x=0;x<w;x++){
            boolean ink=false;
            for(int y=0;y<h;y++)if((pixels[y*w+x]>>>24)>8){ink=true;break;}
            if(ink&&!before)spans++;
            before=ink;
        }
        return spans;
    }

    static void draw(Canvas c,String text,TextPaint paint,int size,int x,int baseline,int width,String lang) {
        paint.setTextSize(size);
        paint.setTextLocale(Locale.forLanguageTag(lang));
        float advance=paint.measureText(text);
        if (advance>width-45)paint.setTextSize(size*(width-45)/advance);
        StaticLayout lines=layout(text,paint,width);
        if(lines.getLineCount()!=1)throw new AssertionError("Wrapped proof "+text);
        c.save();c.translate(x,baseline-lines.getLineBaseline(0));lines.draw(c);c.restore();
    }
    static void label(Canvas c, String text,int x,int y,int size,int color) {
        Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setTypeface(Typeface.DEFAULT_BOLD);p.setTextSize(size);p.setColor(color);
        c.drawText(text,x,y,p);
    }
    static TextPaint pick(String id) {
        TextPaint p=samples.get(id);
        if(p==null)p=samples.get("v"+id.substring(1));
        if(p==null)throw new AssertionError("Missing "+id);
        return p;
    }
    static void proof(String edition) throws Exception {
        Bitmap bitmap=Bitmap.createBitmap(1320, divehi?1620:1490,Bitmap.Config.ARGB_8888);
        Canvas c=new Canvas(bitmap);
        c.drawColor(0xfffcfbf7);
        label(c,"Sora   /   "+edition,42,66,40,0xff16212b);
        label(c,"Android "+Build.VERSION.RELEASE+"   /   API "+Build.VERSION.SDK_INT+"   /   Native rendering",830,64,24,0xff455563);
        Paint rule=new Paint();
        rule.setColor(0xffbdc7cd);rule.setStrokeWidth(2);
        c.drawLine(42,98,1278,98,rule);
        draw(c,"سماء صافية   ·   Clear skies",pick("v400r"),85,42,218,1236,"ar");
        label(c,"WEIGHT",42,302,21,0xffb12b30);
        label(c,"UPRIGHT",332,302,21,0xffb12b30);
        label(c,"ITALIC",961,302,21,0xffb12b30);
        String[] words={"السلام عليكم","الْعَرَبِيَّةُ","مُدَرِّسَةٌ","أَهْلًا وَسَهْلًا","جَزِيرَةٌ","لِإِعَادَةِ","لِآثَارِ","السَّلَامُ عَلَيْكُمْ"};
        for(int i=0;i<8;i++){
            int w=(i+1)*100, y=402+106*i;
            String t=i%3==0?"v":i%3==1?"s":"o";
            if(!samples.containsKey(t+w+"r"))t="v";
            c.drawLine(42,y-77,1278,y-77,rule);
            label(c,""+w,42,y-14,24,0xff43525c);
            label(c,t.equals("v")?"VF":t.equals("s")?"TTF":"OTF",42,y+9,17,0xff687881);
            draw(c,words[i],pick(t+w+"r"),57,121,y,550,"ar");
            draw(c,words[i],pick(t+w+"i"),57,725,y,550,"ar");
        }
        c.drawLine(42,1178,1278,1178,rule);
        draw(c,"سورا ١٢٣٬٤٥٦٫٧٨٪   ·   Sora 123,456.78%",pick("s400r"),57,42,1260,1236,"ar");
        draw(c,"لا   لأ   لإ   لآ     بَبِبُ     شَّ     أُّ     يٍ",pick("o800i"),58,42,1372,1236,"ar");
        if(divehi)draw(c,"ދިވެހި ބަސް     ޤޫ  ފޭ  ޕޫ  ތާ  ވި     ·     Malé",pick("v500r"),65,42,1510,1236,"dv");
        try(FileOutputStream f=new FileOutputStream("android.png")){
            if(!bitmap.compress(Bitmap.CompressFormat.PNG,100,f))throw new AssertionError("PNG encoding");
        }
        bitmap.recycle();
    }
    public static void main(String[] args){
        try{
            init();
            System.out.println("SDK\t"+Build.VERSION.SDK_INT+"\t"+Build.FINGERPRINT);
            divehi=args[1].equals("dv");
            List<String> words=Files.readAllLines(Paths.get("words.tsv"));
            for(String row:Files.readAllLines(Paths.get("manifest.tsv")))run(row.split("\t"),words);
            proof(args[0]);
            System.out.println("END\t"+samples.size()+"\t"+runs+"\t"+glyphCount+"\t"+mixed+"\t"+mixedRuns);
        }catch(Throwable t){t.printStackTrace(System.err);System.exit(2);}
    }
}
