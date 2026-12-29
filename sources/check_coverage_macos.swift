// Run from the repository root with swift sources/check_coverage_macos.swift
// or pass an explicit list of Sora 2.202 variable and/or static desktop files.
// Read the files privately. Never register, activate or install them.
import CoreText
import Foundation

// Match the 24 exemplar languages in check_coverage.py, with language tags
// for the native shaper. Include joined text and sequences with two marks.
let samples: [(String, String)] = [
    ("az-Latn", "Azərbaycan dili Əli Bakı Çç Əə Ğğ Iı İi Öö Şş Üü"),
    ("vi", "Tiếng Việt Đường phố Hà Nội Nguyễn Thị Hương Ắ ằ ẳ ẵ ặ Ấ ầ ẩ ẫ ậ Ớ ờ ở ỡ ợ Ứ ừ ử ữ ự ỵ"),
    ("ha", "Ƙasar Hausa Ɓangare ɗaya Ɓɓ Ɗɗ Ƙƙ Ƴƴ"),
    ("yo", "Èdè Yorùbá Ẹ káàárọ̀ Ọjọ́ Ilé ẹ̀kọ́ Ṣṣ É̩ è̩ Ó̩ ò̩ ǐ Ǐ ǒ Ǒ ǒ̩ Ǒ̩"),
    ("ig", "Asụsụ Igbo Ụlọ akwụkwọ Ị́ ị̀ Ọ́ ọ̀ Ụ́ ụ̀ Ṅṅ Ḿḿ Ǹǹ Ɵɵ"),
    ("ff-Latn", "Fulfulde Ɓɓ Ɗɗ Ññ Ŋŋ Ƴƴ"),
    ("pcm", "Naijá Pidgin Éé Ẹẹ Ẹ́ẹ́ Óó Ọọ Ọ́ọ́"),
    ("bm", "Bamanankan Ɛɛ Ɔɔ Ɲɲ Ŋŋ"),
    ("tw", "Akuapem Twi Ɛɛ Ɔɔ"),
    ("fa", "زبان فارسی خانۀ من خانهٔ من کتاب‌ها"),
    ("ps", "پښتو ژبه نړۍ ځ څ ډ ړ ږ ښ ګ ڼ ۍ ې"),
    ("ckb", "سڵاو ڕۆژ باش کوردیی ناوەندی ڕ ڤ ڵ ۆ ێ ە"),
    ("ug", "ئۇيغۇرچە ئۇيغۇر تىلى ئا ئە ئو ئۇ ئۆ ئۈ ئې ئى"),
    ("sd-Arab", "سنڌي ٻولي جھ گھ ٿ ڀ ڄ ڃ ڇ ڊ ڌ ڍ ڏ ڙ ڦ ڪ ڱ ڳ ڻ"),
    ("el", "Ελληνικά αὐτός Ίδιος άϊΐΰ Ήλιος Ωμέγα π Π"),
    ("ta", "தமிழ் வணக்கம் ஸ்ரீ க்ஷேத்திரம் இன்று ௧௨௩"),
    ("te", "తెలుగు శ్రీ విద్య క్షేత్రం వార్తలు ౧౨౩"),
    ("kn", "ಕನ್ನಡ ಸಂಸ್ಕೃತಿ ಕ್ಷೇತ್ರ ಶಿಕ್ಷಣ ಬೆಂಗಳೂರು ೧೨೩"),
    ("ml", "മലയാളം കേരളം നമസ്കാരം ക്ഷി ശ്രീ ൧൨൩"),
    ("gu", "ગુજરાતી શિક્ષણ ક્ષેત્ર કર્મ શ્રી ક્રાંતિ ૧૨૩"),
    ("or", "ଓଡ଼ିଆ ଭାଷା ଶିକ୍ଷା କ୍ଷ ଜ୍ଞ ନମସ୍କାର ୧୨୩"),
    ("pa-Guru", "ਪੰਜਾਬੀ ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ ਪ੍ਰੇਮ ਵਿੱਚ ੧੨੩"),
    ("si", "සිංහල ආයුබෝවන් ශ්‍රී ලංකාව ක්ෂ ඥ"),
    ("lo", "ພາສາລາວ ສະບາຍດີ ເມືອງ ນ້ຳ ກຸ່ມ ໑໒໓"),
]

// Swift's normal String equality would collapse distinct Unicode encodings.
let rows: [(String, String, String)] = samples.flatMap { language, original in
    var inputs = [(language, "NFC", original.precomposedStringWithCanonicalMapping)]
    let nfd = original.decomposedStringWithCanonicalMapping
    if !inputs[0].2.utf8.elementsEqual(nfd.utf8) { inputs.append((language, "NFD", nfd)) }
    return inputs
}

struct Failure: Error, CustomStringConvertible {
    let description: String
    init(_ message: String) { description = message }
}

let weightID = NSNumber(value: 0x77676874)  // OpenType 'wght'
let headTag: CTFontTableTag = 0x68656164

func selectedWeight(_ font: CTFont) -> Int {
    let axes = CTFontCopyVariation(font) as NSDictionary?
    // CoreText can omit a default axis value.
    return (axes?[weightID] as? NSNumber)?.intValue ?? 400
}

func instance(_ base: CTFont, weight: Int) throws -> CTFont {
    let descriptor = CTFontDescriptorCreateWithAttributes([
        kCTFontVariationAttribute: [weightID: weight]
    ] as CFDictionary)
    let font = CTFontCreateCopyWithAttributes(base, 0, nil, descriptor)
    guard selectedWeight(font) == weight else {
        throw Failure("CoreText did not select weight \(weight)")
    }
    return font
}

func check(_ font: CTFont, _ label: String) throws -> Int {
    let expected = CTFontCopyPostScriptName(font) as String
    let glyphCount = CTFontGetGlyphCount(font)
    let weight = selectedWeight(font)
    guard let header = CTFontCopyTable(font, headTag, []) as Data?,
          CTFontCopyName(font, kCTFontVersionNameKey) as String? == "Version 2.202" else {
        throw Failure("\(label) is not a Sora 2.202 font")
    }
    var total = 0
    for (language, form, text) in rows {
        let attributes: [NSAttributedString.Key: Any] = [
            NSAttributedString.Key(kCTFontAttributeName as String): font,
            NSAttributedString.Key(kCTLanguageAttributeName as String): language,
        ]
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attributes))
        let length = CTLineGetTypographicBounds(line, nil, nil, nil)
        let context = "\(label) \(language) \(form)"
        guard length.isFinite, length > 0, CTLineGetGlyphCount(line) > 0 else {
            throw Failure("\(context) produced an empty or invalid line")
        }
        for run in CTLineGetGlyphRuns(line) as! [CTRun] {
            let attrs = CTRunGetAttributes(run) as NSDictionary
            let actual = attrs[kCTFontAttributeName] as! CTFont
            let name = CTFontCopyPostScriptName(actual) as String
            guard name == expected, selectedWeight(actual) == weight, CTFontGetGlyphCount(actual) == glyphCount,
                  CTFontCopyTable(actual, headTag, []) as Data? == header else {
                throw Failure("\(context) used \(name) instead of the private \(expected) face in \(text)")
            }
            let count = CTRunGetGlyphCount(run)
            guard count > 0 else { continue }
            var ids = [CGGlyph](repeating: 0, count: count)
            var points = [CGPoint](repeating: .zero, count: count)
            CTRunGetGlyphs(run, CFRange(), &ids)
            CTRunGetPositions(run, CFRange(), &points)
            for i in ids.indices {
                guard ids[i] > 0, Int(ids[i]) < glyphCount, points[i].x.isFinite, points[i].y.isFinite else {
                    var indices = [CFIndex](repeating: 0, count: count)
                    CTRunGetStringIndices(run, CFRange(), &indices)
                    throw Failure("\(context) invalid glyph \(ids[i]) at UTF-16 offset \(indices[i]) in \(text)")
                }
            }
            total += count
        }
    }
    return total
}

func run(_ path: String) throws -> (Int, Int) {
    let url = URL(fileURLWithPath: path)
    guard let provider = CGDataProvider(url: url as CFURL), let face = CGFont(provider) else {
        throw Failure("Cannot open \(path)")
    }
    let base = CTFontCreateWithGraphicsFont(face, 48, nil, nil)
    let variable = CTFontCopyVariationAxes(base) != nil
    if url.lastPathComponent.contains("[wght]") && !variable {
        throw Failure("Expected the weight axis in \(path)")
    }
    let weights = variable ? [100, 200, 300, 400, 500, 575, 600, 700, 800] : [0]
    var total = 0
    for w in weights {
        let font = variable ? try instance(base, weight: w) : base
        let label = variable ? "\(url.lastPathComponent) wght=\(w)" : url.lastPathComponent
        total += try check(font, label)
    }
    print("\(url.lastPathComponent)  \(weights.count) instance(s)  \(weights.count * rows.count) lines  \(total) glyphs")
    return (weights.count, total)
}

let defaults = ["Sora[wght].ttf", "Sora-Italic[wght].ttf"].map { "dist/Sora-2.202/fonts/variable/" + $0 }
let args = Array(CommandLine.arguments.dropFirst())
var instances = 0, glyphs = 0
do {
    for file in args.isEmpty ? defaults : args {
        let (n, g) = try autoreleasepool { try run(file) }
        instances += n
        glyphs += g
    }
    print("Passed CoreText for \(samples.count) languages, \(instances) instances, \(rows.count * instances) lines, \(glyphs) glyphs")
} catch {
    FileHandle.standardError.write(Data("FAIL \(error)\n".utf8))
    exit(1)
}
