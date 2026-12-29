"""Build Sora's portable reader proof and validate returned local responses."""

import argparse
from base64 import b64encode
from datetime import datetime
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import platform
import re
import subprocess
from tempfile import TemporaryDirectory

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb

from check_burmese_macos import visible_runs
from metadata import WEIGHTS, static_name, variable_name

# This review round is bound to captured Windows, Office and reader evidence.
REVIEW_VERSION = "2.200"

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "output" / ("Sora-" + REVIEW_VERSION)
OUT = KIT.parent / (KIT.name + "-QA") / "Readers"
BURMESE = ("နှံ့", "နွံ့")
SCHEMA = "sora-reader-2"
PLACEMENT_LANGUAGES = ("az", "yo", "ig", "pcm")
# Language, display label, autonym, short passage, detailed forms, reading prompt.
# Single characters, joined forms and mark sequences in the fifth column
# are deliberate shaping probes and need not be words.
SAMPLES = [
    ("az-Latn", "Azerbaijani", "Azərbaycan dili",
     "Bu gün hava gözəldir. Əli və Aysel Bakıda yaşayırlar.",
     "Əli · Azərbaycan · Günəş · 12,50 ₼\nÇç Əə Ğğ Iı İi Öö Şş Üü",
     "Are Ə and ə distinct at small sizes? Compare the four dotted and dotless I forms."),
    ("vi", "Vietnamese", "Tiếng Việt",
     "Buổi sáng, bầu trời trong xanh. Những đứa trẻ đang đến trường.",
     "Nguyễn Thị Hương · Đường phố Hà Nội\nẮ ằ ẳ ẵ ặ   Ấ ầ ẩ ẫ ậ\nƠ ớ ờ ở ỡ ợ   Ư ứ ừ ử ữ ự",
     "Look at the stacked tones in Nguyễn and trường. Can you read every tone without guessing?"),
    ("ha", "Hausa", "Hausa",
     "Barka da safiya. Yara suna karatu a makaranta.",
     "Ƙasar Hausa · Ɓangare · ɗaya · ƴaƴa\nƁɓ Ɗɗ Ƙƙ Ƴƴ   ₦1,250",
     "Compare the hooks on Ɓ, Ɗ, Ƙ and Ƴ with their lowercase forms. Are any hard to distinguish?"),
    ("yo", "Yoruba", "Yorùbá",
     "Ẹ káàárọ̀. Ṣé àlàáfíà ni? Àwọn ọmọ ń lọ sí ilé ẹ̀kọ́.",
     "Èdè Yorùbá · Ọjọ́ · ilé ẹ̀kọ́\nẸ́ ẹ̀ Ọ́ ọ̀ Ṣ ṣ  Ḿ ḿ Ǹ ǹ\nÉ̩ è̩ Ó̩ ò̩   ǐ",
     "Compare the dots and vertical lines below the vowels. Are the marks clear? Do you encounter i with caron (U+01D0) in contemporary Yoruba? The last example uses i plus a combining caron. Please comment in the notes."),
    ("ig", "Igbo", "Asụsụ Igbo",
     "Ụtụtụ ọma. Ụmụaka na-aga akwụkwọ.",
     "Nnọọ · Ụlọ akwụkwọ · Ịgụ akwụkwọ\nỊ́ ị̀ Ọ́ ọ̀ Ụ́ ụ̀ Ṅ ṅ  Ḿ ḿ Ǹ ǹ",
     "Check the dots below vowels and above Ṅ. Do the upper tones stay distinct? Is the small barred o (U+0275) used in contemporary Igbo? Sora currently lacks this auxiliary character. Please comment in the notes."),
    ("ff-Latn", "Fulah", "Fulfulde",
     "A jaaraama. Jam waali? Jam tan.",
     "Fulfulde · Fulɓe · ɓe · ɗum\nƁɓ Ɗɗ Ññ Ŋŋ Ƴƴ",
     "Are the hooked letters and Ŋ easy to identify? If a spelling is regional, name the variety you use."),
    ("pcm", "Nigerian Pidgin", "Naijá",
     "How you dey? I dey fine. We go see tomorrow.",
     "Naijá · Ẹ́ ẹ̀ Ọ́ ọ̀ · Éé Óó\nCH ch GB gb KP kp SH sh ZH zh",
     "How do the tone marks read on dotted vowels? Look at the spaces inside the two-letter sounds."),
    ("bm", "Bambara", "Bamanankan",
     "I ni sogoma. I ka kɛnɛ wa? N ka kɛnɛ.",
     "Bamanankan · I ni ce · kɛnɛ · ɲɔgɔn\nƐɛ Ɔɔ Ɲɲ Ŋŋ  Ɛ́ ɛ̀ Ɔ́ ɔ̀",
     "Are the open vowels clear? Check the difference between Ɲ and Ŋ and between ɲ and ŋ."),
    ("tw", "Akuapem Twi", "Akuapem Twi",
     "Maakye. Wo ho te sɛn? Me ho yɛ. Meda wo ase.",
     "Ɔman · Ɛnnɛ · sɛn · yɛ\nEe Ɛɛ Oo Ɔɔ   ₵48.50",
     "Compare open and closed E and O in both cases. Do the shapes stay distinct in running text?"),
    ("el", "Modern Greek", "Ελληνικά",
     "Καλημέρα από την Αθήνα! Ο ουρανός είναι γαλανός και ο ήλιος λάμπει.",
     "Άνοιξη · Μαΐου · Γλώσσα · Φως\nΆ Έ Ή Ί Ό Ύ Ώ   ά έ ή ί ό ύ ώ\nϊ ϋ ΐ ΰ   Σ σ ς   ά ά",
     "Check final sigma, the accent on capitals and the spacing of the marks in Μαΐου."),
    ("fa", "Persian", "فارسی",
     "صبح بخیر. امروز آسمان آبی است. کتاب‌ها روی میز هستند.",
     "خانۀ من · خانهٔ من · خانه‌ها\nآسمان · فارسی · کتاب‌ها",
     "Compare the two ezafe spellings. Do the letters on either side of the half-space in کتاب‌ها look natural?"),
    ("ckb", "Sorani Kurdish", "کوردیی ناوەندی",
     "سڵاو، چۆنی؟ ئەمڕۆ کەش و هەوا خۆشە.",
     "ڕۆژ باش · سڵاو · ئەمڕۆ\nڕ ڤ ڵ ۆ ێ ە",
     "Check the marks above and below the letters in سڵاو and ئەمڕۆ. Look for unwanted joins at ە."),
    ("ug", "Uyghur", "ئۇيغۇرچە",
     "ياخشىمۇسىز؟ بۈگۈن ھاۋا ناھايىتى ياخشى.",
     "ئۇيغۇر تىلى · ئۇيغۇرچە · بۈگۈن\nئا ئە ئو ئۇ ئۆ ئۈ ئې ئى\nڭ ۆ ۇ ئۈ ۋ ې ە",
     "Compare the initial vowels and their marks. Do the dots and small signs stay distinct in words?"),
    ("ps", "Pashto", "پښتو",
     "سهار مو پخیر. نن هوا ډېره ښه ده.",
     "پښتو ژبه · نړۍ · ښې چارې\nځ څ ډ ړ ږ ښ ګ ڼ ۍ ې",
     "Compare the shapes and small marks of the retroflex letters. Check the ending of نړۍ."),
    ("sd-Arab", "Sindhi", "سنڌي",
     "سلام، توهان ڪيئن آهيو؟ اڄ موسم سٺي آهي.",
     "سنڌي ٻولي · ڪتاب · جھ · گھ\nٿ ڀ ڄ ڃ ڇ ڊ ڌ ڍ ڏ ڙ ڦ ڪ ڱ ڳ ڻ",
     "Can you distinguish the dot groups on the letters? Inspect the joined shapes in سنڌي ٻولي."),
    ("ta", "Tamil", "தமிழ்",
     "வணக்கம். குழந்தைகள் பள்ளிக்குச் செல்கிறார்கள். அவர்கள் புத்தகம் படிக்கிறார்கள்.",
     "தமிழ்நாடு · எழுத்து · பள்ளி\nஸ்ரீ · க்ஷேத்திரம் · இன்று\n௦௧௨௩௪௫௬௭௮௯  ௹",
     "Look at the pulli dots and the vowel signs on both sides of a letter. Check ஸ்ரீ in italic."),
    ("te", "Telugu", "తెలుగు",
     "నమస్కారం. పిల్లలు పాఠశాలకు వెళ్తున్నారు. వారు పుస్తకాలు చదువుతున్నారు.",
     "అక్షరం · శ్రీ · విద్య · క్షేత్రం\nవార్తలు · విద్యార్థి\n౦౧౨౩౪౫౬౭౮౯",
     "Check below-base consonants and the marks in శ్రీ and విద్యార్థి. Can you read the clusters easily?"),
    ("kn", "Kannada", "ಕನ್ನಡ",
     "ನಮಸ್ಕಾರ. ಮಕ್ಕಳು ಶಾಲೆಗೆ ಹೋಗುತ್ತಾರೆ. ಅವರು ಪುಸ್ತಕಗಳನ್ನು ಓದುತ್ತಾರೆ.",
     "ಸಂಸ್ಕೃತಿ · ಕ್ಷೇತ್ರ · ಶಿಕ್ಷಣ\nಬೆಂಗಳೂರು · ಅಕ್ಷರ\n೦೧೨೩೪೫೬೭೮೯",
     "Look at the lower consonants in ಅಕ್ಷರ and ಕ್ಷೇತ್ರ. Are dependent vowels clear at reading size?"),
    ("ml", "Malayalam", "മലയാളം",
     "നമസ്കാരം. കുട്ടികൾ സ്കൂളിൽ പോകുന്നു. അവർ പുസ്തകങ്ങൾ വായിക്കുന്നു.",
     "കേരളം · കുട്ടികൾ · അക്ഷരം\nക്ഷി · ശ്രീ · ൺ ൻ ർ ൽ ൾ\n൦൧൨൩൪൫൬൭൮൯",
     "Check chillu letters, conjuncts and round counters. Are the spaces between letters comfortable?"),
    ("gu", "Gujarati", "ગુજરાતી",
     "નમસ્તે. બાળકો શાળાએ જાય છે. તેઓ પુસ્તકો વાંચે છે.",
     "અક્ષર · પુસ્તક · શિક્ષણ\nક્ષેત્ર · કર્મ · શ્રી · ક્રાંતિ\n૦૧૨૩૪૫૬૭૮૯  ૱",
     "Check the order and placement of the vowel signs in શિક્ષણ and the joined letters in ક્રાંતિ."),
    ("or", "Odia", "ଓଡ଼ିଆ",
     "ନମସ୍କାର। ପିଲାମାନେ ସ୍କୁଲକୁ ଯାଆନ୍ତି। ସେମାନେ ବହି ପଢ଼ନ୍ତି।",
     "ଓଡ଼ିଆ ଭାଷା · ଶିକ୍ଷା\nଅକ୍ଷର · କ୍ଷ · ଜ୍ଞ\n୦୧୨୩୪୫୬୭୮୯",
     "Check the dot below ଡ଼ and the conjuncts. Compare the digits at lighter and heavier weights."),
    ("pa-Guru", "Punjabi (Gurmukhi)", "ਪੰਜਾਬੀ",
     "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ ਜੀ। ਬੱਚੇ ਸਕੂਲ ਜਾਂਦੇ ਹਨ। ਉਹ ਕਿਤਾਬਾਂ ਪੜ੍ਹਦੇ ਹਨ।",
     "ਪੰਜਾਬੀ ਭਾਸ਼ਾ · ਗੁਰਮੁਖੀ\nਅੱਖਰ · ਪ੍ਰੇਮ · ਵਿੱਚ · ਸਿੱਖਿਆ\n੦੧੨੩੪੫੬੭੮੯",
     "Inspect the headline and the marks above it. Compare doubled consonants and vowel signs in ਸਿੱਖਿਆ."),
    ("si", "Sinhala", "සිංහල",
     "ආයුබෝවන්. ළමයි පාසල් යති. ඔවුහු පොත් කියවති.",
     "සිංහල භාෂාව · ශ්‍රී ලංකාව\nඅකුරු · පොත · ක්ෂ · ඥ\n෦෧෨෩෪෫෬෭෮෯\n"
     # Keep the vowel in the last pair in NFC and NFD, even in normalizing editors.
     "ර්‍ය\u0ddd · ර්‍ය\u0dd9\u0dcf\u0dca",
     "Check the join and vowel in ශ්‍රී. Are upper and lower signs clear in සිංහල and අකුරු? "
     "Compare the last pair. Do both read the same? Check the mark above ය and the vowel to its right. "
     "If they differ, identify the left or right example and name the app."),
    ("lo", "Lao", "ພາສາລາວ",
     "ສະບາຍດີ ເດັກນ້ອຍໄປໂຮງຮຽນ ພວກເຂົາອ່ານປຶ້ມ",
     "ວຽງຈັນ · ປື້ມ · ນ້ຳ\nເມືອງ · ກຸ່ມ · ສະບາຍດີ\n໐໑໒໓໔໕໖໗໘໙",
     "Check the stacked marks above ນ້ຳ and the lower vowel in ກຸ່ມ. Look for collisions in the passage."),
    ("my", "Burmese", "မြန်မာစာ",
     "မင်္ဂလာပါ။ ကလေးတွေ ကျောင်းသွားကြတယ်။ သူတို့ စာအုပ်ဖတ်ကြတယ်။",
     "နှံ့ · နွံ့ · စက္ကန့်၂\nန့်꠸  န့် ꠸    န့်꠹  န့် ꠹",
     "Compare the upper ring in the two pairs below. In the last line check whether either mixed-script sign touches the lower dot."),
]


def digest(data):
    return sha256(data).hexdigest()


def compact(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def compare_burmese(kit, directory):
    """Capture the two outstanding ring-placement cases on new, private static faces."""
    paths = [kit / "fonts/ttf" / (static_name(w, i) + ".ttf") for w in WEIGHTS for i in (False, True)]
    hashes = {p.name: digest(p.read_bytes()) for p in paths}
    cache = directory / "Burmese.json"
    if platform.system() != "Darwin":
        if not cache.exists():
            raise ValueError("Run on macOS first to create the static Core Text capture")
        data = json.loads(cache.read_text())
        if data["sha256"] != hashes:
            raise ValueError("Refresh the Core Text capture on macOS for these fonts")
        return data
    with TemporaryDirectory() as tmp:
        native = Path(tmp) / "native"
        subprocess.run(["swiftc", Path(__file__).with_name("check_burmese_macos.swift"), "-o", native], check=True)
        result = subprocess.run([native, *paths], input="\n".join(BURMESE) + "\n",
                                text=True, stdout=subprocess.PIPE, check=True)
    lines = iter(result.stdout.splitlines())
    rows = []
    for p in paths:
        font = hb.Font(hb.Face(p.read_bytes()))
        if font.face.upem != 1000:
            raise ValueError(f"Expected 1,000 units per em for {p.name}")
        records = []
        paths_by_gid = {}
        for word in BURMESE:
            reference, native = visible_runs(font, word, next(lines))
            ring = font.get_nominal_glyph(0x1036)
            position_a, = [x for gid, x, y in native if gid == ring]
            position_b, = [x for gid, x, y in reference if gid == ring]
            for gid, _, _ in reference:
                pen = SVGPathPen(None)
                font.draw_glyph_with_pen(gid, pen)
                paths_by_gid[str(gid)] = pen.getCommands()
            records.append(dict(text=word, core=native, hb=reference, ring=ring, dx=position_a-position_b))
        rows.append(dict(file=p.name, weight=WEIGHT_BY_NAME[p.name], italic="Italic" in p.name,
                         records=records, paths=paths_by_gid))
    if next(lines, None) is not None:
        raise ValueError("Unexpected extra native run")
    data = dict(sha256=hashes, macOS=platform.mac_ver()[0], harfBuzz=hb.version_string(), rows=rows)
    write_json(cache, data)
    return data


WEIGHT_BY_NAME = {static_name(w, i) + ".ttf": w for w in WEIGHTS for i in (False, True)}


PAGE = r"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src data:; img-src data:; form-action 'none'; base-uri 'none'">
<title>Sora · Reader review</title>
<style>
__FACES__
:root{font:420 15px/1.55 Sora,system-ui,sans-serif;--ink:#242422;--soft:#686762;--line:#cecdc5;--red:#b41e2b;
 --paper:#f9f8f3;--accent:#d11e2a;color:var(--ink);background:var(--paper);font-synthesis:none}
*{box-sizing:border-box;min-width:0}
body{margin:0 auto;padding:0 clamp(14px,4vw,68px);max-width:1510px}
button,select,input,textarea{font:inherit;color:inherit;accent-color:var(--red)}
button,select,input[type=text],textarea{width:100%;border:1px solid #b6b4ad;background:white;padding:.62em .72em;border-radius:4px}
select,button,input[type=checkbox],label:has(input[type=checkbox]){cursor:pointer}
button{font-weight:590}
button:hover,select:hover{border-color:var(--ink)}
:focus-visible{outline:3px solid #296ac5;outline-offset:3px}
header,.row,footer{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
header{border-bottom:1px solid var(--ink);padding:21px 0;margin-bottom:28px}
b.logo{font-weight:690;letter-spacing:-.05em;font-size:1.75rem;display:flex;align-items:center;gap:.38em}
.logo svg{width:1em;height:1em;color:var(--accent)}
header small,footer,p,.small{font-size:.87rem;color:var(--soft)}
header div{display:flex;gap:16px;align-items:baseline;flex-wrap:wrap}
header span,.kicker{font-size:.75rem;letter-spacing:.09em;font-weight:660;text-transform:uppercase}
.kicker{color:var(--red)}
main{display:grid;grid-template-columns:minmax(0,1.9fr) minmax(320px,1fr);gap:clamp(26px,4vw,62px)}
h1,h2,p{margin:0}
h1{font-weight:620;font-size:clamp(1.75rem,3.1vw,3.5rem);line-height:1.22;letter-spacing:-.045em;overflow-wrap:anywhere}
h2{font-size:1.16rem;letter-spacing:-.025em;line-height:1.45;font-weight:640}
#picker{width:min(100%,275px)}
.hero{padding:20px clamp(16px,3vw,38px) 32px;margin-top:20px;background:var(--accent);color:white;border-radius:5px}
.hero .kicker,.hero .small{color:white}
#title{font-size:clamp(1.8rem,5.4vw,5.6rem);line-height:1.5;padding:20px 0}
.read{font-weight:var(--weight,400);font-style:var(--slant,normal);white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.75}
#bodyText{font-size:var(--size,26px);line-height:1.85;border-top:1px solid #ffffff75;padding-top:20px}
.tools,.twins{display:grid;gap:14px;grid-template-columns:repeat(2,minmax(0,1fr))}
.tools{grid-template-columns:1fr 1fr auto;gap:24px;margin:20px 0 26px;align-items:center}
.tools label,.tools span{display:flex;align-items:center;justify-content:space-between;gap:8px}
.tools div{display:grid;gap:6px}
.tools input[type=range]{margin:0;width:100%}
.tools input[type=checkbox],form input[type=checkbox]{width:17px;height:17px;margin:2px 0;flex-shrink:0}
label{font-size:.87rem;font-weight:560}
output{font-variant-numeric:tabular-nums}
.sheet,form{border-top:1px solid var(--ink);padding:18px 0 24px}
.sheet p{font-size:.96rem;margin:.55rem 0;color:var(--ink)}
#details{font-size:clamp(1.4rem,2.7vw,2.4rem);margin:20px 0}
.check{display:flex;gap:10px;align-items:flex-start}
.actions{border-top:1px solid var(--line);padding-top:15px}
.actions button,.link{padding:0;border:0;border-radius:0;background:none;text-decoration:underline;text-underline-offset:3px;font-size:.84rem;width:auto}
#custom{font-size:var(--size,26px);resize:vertical;min-height:120px;margin-top:12px}
#custom::placeholder{font:400 14px/1.4 Sora,sans-serif}
#custom[dir=rtl]::placeholder{direction:ltr;text-align:right}
#presets{gap:6px 28px}
#presets div{border-bottom:1px solid var(--line);padding:10px 0 16px;font-size:1.52rem;line-height:1.7;overflow-wrap:anywhere}
#presets small{display:block;font:530 .82rem/1.7 Sora,sans-serif;color:var(--soft)}
form{background:white;border:1px solid var(--line);border-radius:5px;padding:clamp(16px,2vw,29px);display:grid;gap:15px}
form label>select,form label>input[type=text],form label>textarea,.hint{display:block;margin-top:6px}
form textarea{resize:vertical;min-height:108px;font-size:.97rem;font-weight:400;line-height:1.65}
form input[type=text],form select{font-weight:440}
form .hint{font-size:.79rem;font-weight:400;color:var(--soft)}
#export{background:var(--ink);border-color:var(--ink);color:white}
#export:hover{background:var(--red);border-color:var(--red)}
#export:disabled{background:#6e6d68;border-color:#6e6d68;cursor:default}
#status{font-size:.84rem;color:var(--red);overflow-wrap:anywhere}
#status:empty{display:none}
details{margin-top:20px;overflow-wrap:anywhere;font-size:.87rem}
summary{cursor:pointer;font-weight:600}
pre{white-space:pre-wrap;overflow-wrap:anywhere}
footer{border-top:1px solid var(--ink);padding:19px 0 32px;margin-top:18px}
#burmese .twins div,#comparison .twins div{background:white;text-align:center;padding:12px;font-weight:620}
#comparison h3{font-size:.93rem;margin:21px 0 9px}
#comparison img,#comparison svg{max-width:100%;display:block;margin:7px auto}
#comparison img{image-rendering:pixelated}
#comparison svg{width:180px;max-height:126px}
#comparison select{margin-top:10px}
@media(max-width:600px){#comparison .twins{grid-template-columns:1fr;gap:4px}}
#burmese svg{width:100%;max-height:202px;display:block}
#burmese h2{margin:10px 0}
#burmese h3{margin:18px 0 12px;font-size:1.4rem;font-weight:510}
#burmese select{margin-top:11px}
#alert{margin:0 0 24px;color:var(--red);font-size:1.05rem;font-weight:550}
[hidden]{display:none!important}
@media(max-width:860px){main{grid-template-columns:minmax(0,1fr);gap:2px}header{padding:14px 0;margin-bottom:22px}}
@media(max-width:530px){header div{gap:10px}header small{display:none}.tools{grid-template-columns:1fr 1fr;gap:18px}.tools label[for=italic]{justify-self:start}
#picker{width:100%;max-width:none}#presets{grid-template-columns:minmax(0,1fr)}.hero{padding-bottom:18px}#title{padding:12px 0}}
@media print{body{max-width:none;background:white}.hero{color:var(--ink);background:white;border:1px solid var(--ink)}.hero .small,.hero .kicker{color:var(--ink)}
aside,.tools,.actions,#picker,#custom,#sandbox,details,#previewSettings,footer{display:none}main{display:block}.hero,.sheet{break-inside:avoid}}
</style>
<header><div><b class="logo"><svg viewBox="0 0 32 32" aria-hidden="true"><path d="M1 4H31M2 11H30M16 4V11L3 29M16 11L29 29" stroke="currentColor" stroke-width="3.6" fill="none"/></svg>Sora</b>
<span>Reader review</span></div><small>Version __VERSION__ &nbsp; / &nbsp; Offline</small></header>
<noscript>Open this file in a browser with JavaScript enabled to see the samples.</noscript>
<p id="alert" role="alert" hidden>The font files did not load. Reopen the original HTML in a browser before reviewing.</p>
<main>
<article>
<div class="row"><h1 id="language"></h1><select id="picker" aria-label="Review language"></select></div>
<section class="hero">
<div class="row"><span class="kicker" id="tag"></span><span id="setting" class="small"></span></div>
<div class="read" id="title"></div><div class="read" id="bodyText"></div>
</section>
<div class="tools">
<div><label for="weight">Weight <output id="w"></output></label><input id="weight" type="range" min="100" max="800" step="100" value="400"></div>
<div><label for="size">Size <output id="s"></output></label><input id="size" type="range" min="14" max="42" value="25"></div>
<label for="italic"><input type="checkbox" id="italic"> Italic</label>
</div>
<section class="sheet">
<h2>Close reading</h2><p id="prompt"></p>
<div id="details" class="read"></div>
<div class="row actions"><label class="check"><input type="checkbox" id="tnum"> Tabular figures</label><button id="reset" type="button">Reset display</button></div>
</section>
<section class="sheet" id="comparison" hidden>
<h2 id="comparisonTitle"></h2>
<p id="comparisonPrompt"></p>
<div id="examples"></div>
</section>
<section class="sheet" id="burmese" hidden>
<h2>Compare the upper ring</h2>
<p>For each word, compare A and B. The drawings show measured positions in the desktop TrueTypes. Move the weight slider and try italic. Use the notes if your preference changes.</p>
<div id="pairs"></div>
</section>
<section class="sheet"><h2>Compare the four styles</h2>
<div class="twins" id="presets"></div></section>
<section id="sandbox" class="sheet">
<h2>Try your own text</h2><p>Only your review form goes into the download. To report a word from this box, copy it into your notes.</p>
<textarea id="custom" class="read" aria-label="Try your own text" placeholder="Type or paste a familiar phrase"></textarea>
</section>
</article>
<aside>
<form id="response">
<h2>What did you notice?</h2>
<p>Read the passage and compare the four styles. Check the details at a comfortable size. If the wording seems unusual, mention that separately from the letter shapes.</p>
<label>Reading experience
<select id="experience" required>
<option value="">Choose one</option><option value="native">Native reader</option><option value="fluent">Fluent reader</option>
<option value="other">Other feedback</option></select></label>
<label>Reader code
<input id="alias" type="text" required maxlength="32" pattern="[A-Za-z0-9_]{1,32}" autocomplete="off" placeholder="e.g. reader_07">
<span class="hint">Choose a nickname using letters A–Z, numbers or underscores. No personal information is needed.</span></label>
<label>Language variety <span class="hint">Optional. Which regional variety or spelling tradition do you read?</span>
<input id="variety" type="text" dir="auto" maxlength="100" autocomplete="off"></label>
<label>Overall result
<select id="verdict" required>
<option value="">Choose one</option><option value="accept">Reads naturally</option><option value="revise">Needs changes</option>
<option value="unsure">I am unsure</option></select></label>
<label>Notes
<textarea id="notes" maxlength="4000" placeholder="Quote a word. Describe the issue, weight and style, and what you expected." dir="auto"></textarea>
<span class="hint">Required if you suggest a change or are unsure. Include your device and app if relevant.</span></label>
<label class="check"><input type="checkbox" id="confirm" required><span>I read these samples and compared upright and italic at 400 and 700.</span></label>
<button type="submit" id="export" disabled>Download my review</button>
<div id="status" role="status"></div>
<p>Send the JSON file to your review coordinator privately. Nothing is uploaded. Each download covers one language. Your drafts disappear when you close or reload this page.</p>
</form>
<details><summary>What goes in the review?</summary>
<p>It includes the language, form responses, time, current settings, the font and proof identifiers, and your comparison choices. The reader code is self-reported. A download records feedback and cannot establish identity.</p>
<pre id="files"></pre>
</details>
<details><summary>Font license and credits</summary><pre>__LICENSE__</pre></details>
</aside>
</main>
<footer><span>Sora __VERSION__ &nbsp; / &nbsp; Language review</span><span id="position"></span></footer>
<script id="data" type="application/json">__DATA__</script>
<script>
const $=id=>document.getElementById(id);
const data=JSON.parse($('data').textContent);
const samples=data.samples;
const languages=Object.keys(samples);
const drafts=new Map();
const fields=['alias','experience','variety','verdict','notes','confirm','custom','weight','italic','size','tnum'];
const defaults={alias:'',experience:'',variety:'',verdict:'',notes:'',confirm:false,custom:'',weight:'400',italic:false,size:'25',tnum:false};
const pairLabels=['A','B','Either','Neither','Unsure'];
let lang='';
let ready=false;
function inputs(){
  const result={};
  for(const id of fields)result[id]=$(id).type==='checkbox'?$(id).checked:$(id).value;
  if(lang==='my')result.pairs=[0,1].map(n=>$('choice'+n).value);
  if(data.comparisons[lang])result.placements=[0,1].map(n=>$('placement'+n).value);
  return result;
}
function go(){
  const chosen=location.hash.slice(1);
  const key=languages.includes(chosen)?chosen:languages[0];
  if(key===lang)return;
  if(lang)drafts.set(lang,inputs());
  lang=key;
  const draft=drafts.get(key)||defaults;
  const sample=samples[key];
  $('picker').value=lang;
  $('language').textContent=sample.label;
  $('title').textContent=sample.name;
  $('bodyText').textContent=sample.passage;
  $('details').textContent=sample.forms;
  $('prompt').textContent=sample.prompt;
  $('tag').textContent=sample.lang;
  $('position').textContent='Language '+(languages.indexOf(lang)+1)+' of '+languages.length;
  document.title=sample.label+' · Sora reader review';
  for(const node of document.querySelectorAll('.read')){
    node.lang=sample.lang;
    node.dir=sample.dir;
  }
  $('presets').replaceChildren();
  for(const [weight,italic,title] of [[400,false,'Regular'],[400,true,'Italic'],[700,false,'Bold'],[700,true,'Bold Italic']]){
    const line=document.createElement('div'),label=document.createElement('small'),txt=document.createElement('span');
    label.textContent=weight+'  /  '+title;
    txt.lang=sample.lang;txt.dir=sample.dir;txt.style.display='block';txt.textContent=sample.passage;
    txt.style.fontWeight=weight;txt.style.fontStyle=italic?'italic':'normal';
    line.append(label,txt);$('presets').append(line);
  }
  for(const id of fields){
    if($(id).type==='checkbox')$(id).checked=draft[id];else $(id).value=draft[id];
  }
  $('burmese').hidden=lang!=='my';
  showComparisons(draft);
  if(lang==='my'){
    for(const n of [0,1])$('choice'+n).value=draft.pairs?.[n]||'';
  }
  $('status').textContent='';
  $('notes').setCustomValidity('');
  show();
}
function showComparisons(draft){
  const rows=data.comparisons[lang];
  $('examples').replaceChildren();
  $('comparison').hidden=!rows;
  if(!rows)return;
  const az=lang==='az';
  $('comparisonTitle').textContent=az?'Compare the dot in Əli':'Compare the height of the accents';
  $('comparisonPrompt').textContent=az
    ?'Look at the last letter in each word. Which dot position reads more naturally? These drawings use the exact Sora glyphs from two desktop settings.'
    :'Which accent placement is easier to read? These enlarged samples show two spellings of the same text rendered by Windows. Check the marks above and below each letter.';
  for(const [i,row] of rows.entries()){
    const title=document.createElement('h3');
    title.textContent=row.label;
    const pair=document.createElement('div');pair.className='twins';
    for(const key of ['A','B']){
      const box=document.createElement('div');box.textContent=key;
      const alt=key+' · '+row.label+' · '+row.text;
      if(az){
        const ns='http://www.w3.org/2000/svg';
        const svg=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
        svg.setAttribute('viewBox',row.viewBox);svg.setAttribute('role','img');svg.setAttribute('aria-label',alt);
        path.setAttribute('d',row[key]);path.setAttribute('fill','var(--ink)');svg.append(path);box.append(svg);
      }else{
        const image=new Image();image.alt=alt;image.width=row.width*2;
        image.src='data:image/png;base64,'+row[key];box.append(image);
      }
      pair.append(box);
    }
    const select=document.createElement('select');select.id='placement'+i;
    select.setAttribute('aria-label','Placement preference for '+row.label);
    select.add(new Option('Choose a placement',''));
    pairLabels.forEach(t=>select.add(new Option(t,t)));
    select.value=draft.placements?.[i]||'';
    $('examples').append(title,pair,select);
  }
}
function makePairs(){
  for(const [i,row] of data.burmese.rows[0].records.entries()){
    const heading=document.createElement('h3');
    heading.textContent=row.text;heading.lang='my';
    const pair=document.createElement('div');pair.className='twins';
    for(const key of ['core','hb']){
      const box=document.createElement('div');
      box.textContent=key==='core'?'A':'B';
      const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
      svg.id=key+i;svg.setAttribute('viewBox','-180 -1030 1390 1450');
      svg.setAttribute('role','img');svg.setAttribute('aria-label',row.text+' '+box.textContent);
      box.append(svg);pair.append(box);
    }
    const choices=document.createElement('select');
    choices.id='choice'+i;choices.setAttribute('aria-label','Preference for '+row.text);
    choices.add(new Option('Choose a placement',''));
    pairLabels.forEach(t=>choices.add(new Option(t,t)));
    $('pairs').append(heading,pair,choices);
  }
}
function show(){
  const w=Number($('weight').value),italic=$('italic').checked;
  const size=$('size').value+' px';
  $('w').textContent=w;$('s').textContent=size;
  $('setting').textContent=w+'  /  '+(italic?'Italic':'Upright')+'  /  '+size;
  document.body.style.setProperty('--size',$('size').value+'px');
  document.body.style.setProperty('--weight',w);
  document.body.style.setProperty('--slant',italic?'italic':'normal');
  for(const node of document.querySelectorAll('.read')){
    node.style.fontVariantNumeric=$('tnum').checked?'tabular-nums':'normal';
  }
  if(lang!=='my')return;
  const sample=data.burmese.rows.find(s=>s.italic===italic && s.weight===w);
  for(const [n,word] of sample.records.entries()){
    for(const mode of ['core','hb']){
      const parent=$(mode+n);parent.replaceChildren();
      for(const [gid,x,y] of word[mode]){
        const path=document.createElementNS('http://www.w3.org/2000/svg','path');
        path.setAttribute('d',sample.paths[gid]);
        path.setAttribute('transform','translate('+x+' '+(-y)+') scale(1 -1)');
        path.setAttribute('fill','var(--ink)');parent.append(path);
      }
    }
  }
}
function submit(event){
  event.preventDefault();
  if(!ready)return;
  const sample=samples[lang],input=inputs();
  if(input.verdict!=='accept' && !input.notes.trim()){
    $('notes').setCustomValidity('Please add a short note.');$('notes').reportValidity();return;
  }
  if(lang==='my' && input.pairs.some(a=>!a)){
    const select=$('choice'+input.pairs.findIndex(a=>!a));
    $('status').textContent='Select a preference for each Burmese pair.';
    select.focus();return;
  }
  if(input.placements?.some(a=>!a)){
    $('status').textContent='Choose a placement for both examples above.';
    $('placement'+input.placements.findIndex(a=>!a)).focus();return;
  }
  const result={
    schema:data.schema,release:data.release,proof:data.proof,fonts:data.fonts,language:lang,
    reviewer:input.alias,experience:input.experience,variety:input.variety.trim(),verdict:input.verdict,notes:input.notes.trim(),
    checkedFourStyles:input.confirm,recorded:new Date().toISOString(),
    display:{weight:Number(input.weight),italic:input.italic,size:Number(input.size),tabular:input.tnum}
  };
  if(lang==='my')result.ringPreferences=input.pairs;
  if(input.placements)result.placementPreferences=input.placements;
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)+'\n'],{type:'application/json'}));
  a.download='Sora-'+data.release+'-'+lang+'-'+input.alias+'.json';
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000);
  $('status').textContent='Review prepared for '+sample.label+'. Check your downloads for '+a.download;
}
for(const code of languages){
  const s=samples[code];
  $('picker').add(new Option(s.label+'  /  '+s.name,code));
}
$('files').textContent='SHA-256\n'+Object.entries(data.fonts).map(([k,v])=>k+'\n'+v).join('\n\n');
$('picker').onchange=()=>{location.hash=$('picker').value;go()};
window.addEventListener('hashchange',go);
for(const id of ['weight','italic','size','tnum'])$(id).addEventListener('input',show);
$('reset').onclick=()=>{$('weight').value=400;$('size').value=25;$('italic').checked=false;$('tnum').checked=false;show()};
$('response').addEventListener('input',()=>{$('notes').setCustomValidity('');$('status').textContent=''});
$('response').addEventListener('submit',submit);
makePairs();go();
Promise.all(['400 20px Sora','italic 400 20px Sora'].map(s=>document.fonts.load(s))).then(loaded=>{
  if(!loaded.every(f=>f.length && f[0].status==='loaded'))throw Error('Unavailable font');
  ready=true;$('export').disabled=false;
}).catch(()=>{$('alert').hidden=false});
</script>
</html>
"""


def collect(directory, responses, report):
    """Validate original responses locally. Never infer native approval from a pass."""
    manifest = json.loads((directory / "Review.json").read_text())
    if manifest.get("schema") not in ("sora-reader-1", SCHEMA):
        raise ValueError("Unknown reader proof schema")
    if digest((directory / "Reader.html").read_bytes()) != manifest["html_sha256"]:
        raise ValueError("Reader.html does not match the manifest")
    subjects = {code: [] for code in manifest["languages"]}
    resolved = report.resolve()
    if resolved.parent == responses.resolve():
        raise ValueError("Save the report outside the folder of original responses")
    for file in sorted(responses.glob("*.json")):
        raw = file.read_bytes()
        response = json.loads(raw)
        if not isinstance(response, dict) or any(response.get(k) != manifest[k]
                                                  for k in ("schema", "release", "fonts", "proof")):
            raise ValueError(f"{file} belongs to a different proof or font pair")
        lang = response.get("language")
        if (not isinstance(lang, str) or lang not in subjects or not isinstance(response.get("reviewer"), str)
                or not re.fullmatch(r"[A-Za-z0-9_]{1,32}", response["reviewer"])):
            raise ValueError(f"{file} has an invalid language or reviewer code")
        if (response.get("experience") not in ("native", "fluent", "other")
                or response.get("verdict") not in ("accept", "revise", "unsure")
                or response.get("checkedFourStyles") is not True
                or not isinstance(response.get("notes"), str)
                or response["verdict"] != "accept" and not response["notes"].strip()):
            raise ValueError(f"{file} is incomplete")
        latest = manifest["schema"] == SCHEMA
        if latest:
            if not isinstance(response.get("variety"), str) or len(response["variety"]) > 100:
                raise ValueError(f"{file} has an invalid language variety field")
            try:
                when = datetime.fromisoformat(response["recorded"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"{file} has no valid review timestamp") from exc
            if when.tzinfo is None:
                raise ValueError(f"{file} lacks a time zone")
        for field, required in (("ringPreferences", lang == "my"),
                                ("placementPreferences", latest and lang in PLACEMENT_LANGUAGES)):
            if required:
                choices = response.get(field)
                if (not isinstance(choices, list) or len(choices) != 2
                        or any(p not in ("A", "B", "Either", "Neither", "Unsure") for p in choices)):
                    raise ValueError(f"{file} lacks valid {field}")
            elif field in response:
                raise ValueError(f"Unexpected {field} for {lang} in {file}")
        if any(r["reviewer"] == response["reviewer"] for r in subjects[lang]):
            raise ValueError(f"Resolve duplicate responses for {lang} by the same reader before collecting")
        subjects[lang].append({**response, "response_sha256": digest(raw)})
    pending = [code for code, rows in subjects.items() if not any(r["experience"] == "native" for r in rows)]
    # A returned preference is evidence for review, never an automatic sign-off.
    questions = [code for code, rows in subjects.items() if any(
        row["verdict"] != "accept" or any(p in ("Neither", "Unsure") for p in
            row.get("ringPreferences", []) + row.get("placementPreferences", [])) for row in rows)]
    write_json(report, dict(proof=manifest["proof"], no_native_submission=pending,
                            needs_follow_up=questions, submissions=subjects))
    print(f"Collected {sum(map(len, subjects.values()))} responses. {len(pending)} languages lack a native response.")
    print("Confirm reader identity, examine objections and record the decisions separately.")


def platform_comparisons(kit, evidence):
    """Include the actual font-specific differences that need reader judgments."""
    import reader_accents
    import reader_azerbaijani

    az = reader_azerbaijani.comparison(kit, evidence / "Office")
    examples = {"az": [dict(label=label, text=az["text"], viewBox=az["viewBox"],
                            A=style["office"], B=style["raised"], sha256=style["sha256"])
                       for label, style in zip(("Bold", "Bold Italic"), az["styles"], strict=True)]}
    accents = reader_accents.comparison(kit, evidence / "Windows")
    for code, styles in accents.items():
        examples[code] = [dict(label=label, text=styles[w]["textA"], **styles[w])
                          for w, label in (("400", "Regular"), ("800", "ExtraBold Italic"))]
    if set(examples) != set(PLACEMENT_LANGUAGES):
        raise ValueError("Incomplete language comparison set")
    sources = {"office_report": az["report_sha256"],
               "windows_manifest": digest((evidence / "Windows/SHA256SUMS").read_bytes())}
    return examples, sources


def generate(kit, directory, evidence=OUT.parent):
    directory.mkdir(parents=True, exist_ok=True)
    samples = {tag.split("-")[0]: dict(label=label, name=name, passage=passage, forms=forms,
                                     prompt=prompt, lang=tag, dir="rtl" if tag in
                                     ("fa", "ps", "ckb", "ug", "sd-Arab") else "ltr")
               for tag, label, name, passage, forms, prompt in SAMPLES}
    if len(samples) != 25:
        raise ValueError("Expected the 24 audited languages plus Burmese")
    css = []
    hashes = {}
    for italic in (False, True):
        path = kit / "fonts/woff2" / (variable_name(italic) + ".woff2")
        with TTFont(path, lazy=True) as tt:
            if tt["name"].getDebugName(5) != "Version " + REVIEW_VERSION:
                raise ValueError(f"Unexpected font version for {path}")
            cmap = tt.getBestCmap()
            for lang, _, *fields in SAMPLES:
                missing = set(map(ord, "".join(fields))) - cmap.keys() - {10}
                if missing:
                    raise ValueError(f"Missing characters for {lang} in {path}: {sorted(missing)}")
        binary = path.read_bytes()
        hashes[path.name] = digest(binary)
        css.append('@font-face{font-family:Sora;font-weight:100 800;font-style:'
                   + ('italic' if italic else 'normal') + ';src:url(data:font/woff2;base64,'
                   + b64encode(binary).decode('ascii') + ') format("woff2")}')
    examples, sources = platform_comparisons(kit, evidence)
    burmese = compare_burmese(kit, directory)
    payload = dict(schema=SCHEMA, release=REVIEW_VERSION, fonts=hashes, samples=samples, burmese=burmese,
                   comparisons=examples, sources=sources)
    proof = digest(compact(payload).encode("utf-8"))
    payload["proof"] = proof
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    page = (PAGE.replace("__FACES__", "\n".join(css)).replace("__DATA__", data)
            .replace("__VERSION__", REVIEW_VERSION).replace("__LICENSE__", escape((kit / "OFL.txt").read_text())))
    html = page.encode("utf-8")
    (directory / "Reader.html").write_bytes(html)
    manifest = dict(schema=SCHEMA, release=REVIEW_VERSION, fonts=hashes, proof=proof, html_sha256=digest(html),
                    languages={k: s["label"] for k, s in samples.items()}, sources=sources,
                    comparisons={k: [row["label"] for row in rows] for k, rows in examples.items()})
    write_json(directory / "Review.json", manifest)
    links = "\n".join(f'- [{s["label"]} · {s["name"]}](Reader.html#{k})' for k, s in samples.items())
    offsets = [r["dx"] for row in burmese["rows"] for r in row["records"]]
    readme = f"""# Sora {REVIEW_VERSION} reader review

[Open the self-contained reader proof](Reader.html) in a browser. It includes both variable webfonts, font credits and the license. It works offline, including on computers without Sora installed. A file previewer may disable JavaScript.

See the [review decisions](Decisions.md) for the assessed samples, reviewer and scope.

## For readers

1. Choose your language. Read the passage, inspect the details and compare the four styles. Try the weight slider and a familiar phrase of your own.
2. Where you see two placements, choose a preference for each pair. Select your reading experience, enter a reader code and describe the variety you read if you wish. Distinguish spelling or regional preferences from problems with the font. Quote the exact word, weight and style if you report a problem.
3. Download your JSON response and return it privately to your coordinator. Download one file per language. Nothing is sent automatically. Closing or reloading clears drafts.

## Review links

{links}

## For coordinators

A language link opens its sample via the URL fragment. To distribute the proof offline, copy **Reader.html** and tell the reader which language to choose. Retain [Review.json](Review.json) with the returned evidence. It identifies the exact reader page, font hashes and language list. The reader code and experience are self-reported. Validate them independently and record the final decisions separately.

The proof covers 24 language repertoires and an additional Burmese comparison. Generating this kit records no reader decision. Draft passages and diagnostic sequences are themselves open for correction. An approval applies only to the samples and conditions the reader reviewed.

### Comparing the desktop results

The reader file includes the following fixed examples. Their weights do not change with the slider. Reviewers can choose A, B, either, neither or unsure. The two answers appear in display order in `placementPreferences`.

- For [Azerbaijani](Reader.html#az), A shows the ordinary dotted i that both [Office applications](../Office/README.md) exported in **Əli**. B shows the raised local form. Both examples use the tested Sora outlines and shaping advances in Bold, then Bold Italic.
- For [Yoruba](Reader.html#yo), [Igbo](Reader.html#ig) and [Nigerian Pidgin](Reader.html#pcm), A shows composed characters and B shows separate combining marks. Both are [Windows captures](../Windows/ARM64/Latin.png) at 48 pixels per em, first Regular, then ExtraBold Italic.

The [Sinhala pair](Reader.html#si) at the end of “Close reading” compares the same syllable in NFC and NFD. Both should show a clear reph above ය and a distinct long vowel to its right. The [Sinhala notes](Sinhala.md) give the exact input sequences, the Windows results and a spacing example for teaching materials.

The [Burmese capture](Burmese.json) uses all 16 static TrueTypes. The two preference fields correspond to **နှံ့** and **နွံ့** in that order. A shows Core Text on macOS {burmese["macOS"]} and B shows HarfBuzz {burmese["harfBuzz"]}. For these captures, the ring in A is {-max(offsets):g} to {-min(offsets):g} design units farther left. The proof also compares the two North Indic signs adjacent to and separated from the Burmese lower dot. These mixed strings test spacing.

## Reproduce and collect

Use the coverage build environment from the project root. The first capture requires macOS and Swift. Elsewhere, an existing capture can be reused when the font hashes match. The generator checks the matching Windows and Office evidence in the QA folder. Use `--evidence` to supply another copy. Preserve the reader HTML and manifest together for each round. The browser test requires Node, Playwright and Chromium.

```sh
.venv/bin/python -B sources/review_coverage.py
node sources/check_coverage_readers.cjs
.venv/bin/python -B sources/review_coverage.py --responses /path/to/private/responses --report /path/to/private/report.json
```

The last command checks the response headers, timestamp and required fields, rejects duplicate reader codes within a language and reports missing native submissions. Place only original response JSON files from one round in the input folder. For responses from an earlier proof, supply its extracted folder with `--output`. The `needs_follow_up` list includes requested changes, uncertainty and comparisons for which neither placement works. Keep comments and the combined report private. A returned form alone cannot establish identity or prove acceptance.
"""
    (directory / "README.md").write_text(readme, encoding="utf-8")
    print(f"Built {directory / 'Reader.html'} with {len(samples)} languages and {len(burmese['rows'])*2} Burmese comparisons.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, default=KIT)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--evidence", type=Path, default=OUT.parent)
    parser.add_argument("--responses", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.responses or args.report:
        if not (args.responses and args.responses.is_dir() and args.report):
            parser.error("Provide a response folder with --responses and output file with --report")
        collect(args.output, args.responses, args.report)
    else:
        generate(args.kit, args.output, args.evidence)


if __name__ == "__main__":
    main()
