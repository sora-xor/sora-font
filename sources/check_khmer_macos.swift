// Check that adding clearance at a Khmer text boundary never moves the
// upper mark relative to its own base. Run directly on the built fonts.
import CoreText
import Foundation

struct Glyph {
    let id: CGGlyph
    let origin: CGPoint
}

func shape(_ text: String, _ font: CTFont) -> [Glyph] {
    let attributes: [NSAttributedString.Key: Any] = [
        NSAttributedString.Key(kCTFontAttributeName as String): font,
        NSAttributedString.Key(kCTLanguageAttributeName as String): "km",
    ]
    let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attributes))
    var result: [Glyph] = []
    for run in CTLineGetGlyphRuns(line) as! [CTRun] {
        let used = (CTRunGetAttributes(run) as NSDictionary)[kCTFontAttributeName] as! CTFont
        precondition(CTFontCopyPostScriptName(used) as String == CTFontCopyPostScriptName(font) as String,
                     "Font fallback in \(text)")
        let count = CTRunGetGlyphCount(run)
        var ids = [CGGlyph](repeating: 0, count: count)
        var origins = [CGPoint](repeating: .zero, count: count)
        CTRunGetGlyphs(run, CFRangeMake(0, count), &ids)
        CTRunGetPositions(run, CFRangeMake(0, count), &origins)
        result += ids.indices.map { Glyph(id: ids[$0], origin: origins[$0]) }
    }
    precondition(result.allSatisfy { $0.id != 0 }, "Missing glyph in \(text)")
    return result
}

let paths = CommandLine.arguments.dropFirst()
precondition(!paths.isEmpty, "Pass one or more Sora TTF or OTF files")
var checks = 0
for path in paths {
    let url = URL(fileURLWithPath: path)
    guard let data = CGDataProvider(url: url as CFURL), let face = CGFont(data) else {
        fatalError("Cannot open \(path)")
    }
    let font = CTFontCreateWithGraphicsFont(face, 1000, nil, nil)
    for syllable in ["រិ", "រី", "រឹ", "រឺ", "វិ", "វី", "វឹ", "វឺ", "រ៊", "រ៏"] {
        let inside = shape("ក" + syllable + "ក", font)
        precondition(inside.count == 4, "Unexpected cluster in \(path) for \(syllable)")
        for (left, right) in [("", ""), ("(", ")"), ("{", "}"), ("“", "”")] {
            let sample = left + syllable + right
            let run = shape(sample, font)
            let i = left.isEmpty ? 0 : 1
            guard run.count == i + 2 + right.count,
                  run[i].id == inside[1].id, run[i+1].id == inside[2].id else {
                fatalError("Unexpected substitution in \(path) for \(sample)")
            }
            let dx = run[i+1].origin.x - run[i].origin.x
            let dy = run[i+1].origin.y - run[i].origin.y
            if abs(dx - (inside[2].origin.x - inside[1].origin.x)) > 1 ||
               abs(dy - (inside[2].origin.y - inside[1].origin.y)) > 1 {
                print("Upper mark moved in \(path) for \(sample)")
                exit(1)
            }
            checks += 1
        }
    }
}
print("Core Text kept marks attached in \(checks) comparisons across \(paths.count) faces.")
