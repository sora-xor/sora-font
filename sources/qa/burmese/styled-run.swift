// Compare a Burmese cluster alone, inside a word and before an actual
// change of slant. The 1000-point size gives one point per design unit.
import Foundation
import CoreText

let weightKey = NSNumber(value: 0x77676874)
let fontKey = NSAttributedString.Key(kCTFontAttributeName as String)
let langKey = NSAttributedString.Key(kCTLanguageAttributeName as String)

func font(_ path: String, _ weight: Int) -> CTFont {
    let url = URL(fileURLWithPath: path) as CFURL
    let cg = CGFont(CGDataProvider(url: url)!)!
    let base = CTFontCreateWithGraphicsFont(cg, 1000, nil, nil)
    guard CTFontCopyVariationAxes(base) != nil else { return base }
    let desc = CTFontDescriptorCreateWithAttributes([kCTFontVariationAttribute: [weightKey: weight]] as CFDictionary)
    let result = CTFontCreateCopyWithAttributes(base, 0, nil, desc)
    let actual = ((CTFontCopyVariation(result) as NSDictionary?)?[weightKey] as? NSNumber)?.intValue ?? 400
    precondition(actual == weight, "Unexpected variable instance")
    return result
}

struct Glyph: Equatable {
    let id: CGGlyph
    let position: CGPoint
    let advance: CGSize
}

func shape(_ left: String, _ face: CTFont, _ right: String = "", _ next: CTFont? = nil) -> ([Glyph], Double) {
    let text = NSMutableAttributedString(string: left, attributes: [fontKey: face, langKey: "my"])
    text.append(NSAttributedString(string: right, attributes: [fontKey: next ?? face, langKey: "my"]))
    let line = CTLineCreateWithAttributedString(text)
    let runs = CTLineGetGlyphRuns(line) as! [CTRun]
    precondition(next == nil || runs.count == 2, "Core Text did not break at the style change")
    var glyphs = [Glyph]()
    for (i, run) in runs.enumerated() {
        let used = (CTRunGetAttributes(run) as NSDictionary)[fontKey] as! CTFont
        let expected = i == 0 ? face : next ?? face
        precondition(CTFontCopyPostScriptName(used) as String == CTFontCopyPostScriptName(expected) as String,
                     "Unexpected font substitution")
        let count = CTRunGetGlyphCount(run)
        var ids = [CGGlyph](repeating: 0, count: count)
        var positions = [CGPoint](repeating: .zero, count: count)
        var advances = [CGSize](repeating: .zero, count: count)
        CTRunGetGlyphs(run, CFRange(), &ids)
        CTRunGetPositions(run, CFRange(), &positions)
        CTRunGetAdvances(run, CFRange(), &advances)
        precondition(!ids.contains(0), "Missing glyph")
        glyphs += ids.indices.map { Glyph(id: ids[$0], position: positions[$0], advance: advances[$0]) }
    }
    return (glyphs, CTLineGetTypographicBounds(line, nil, nil, nil))
}

var comparisons = 0
let followers = CommandLine.arguments.dropFirst().first ?? ""
while let row = readLine() {
    let parts = row.components(separatedBy: "\t")
    let weight = Int(parts[2])!
    let face = font(parts[0], weight)
    let alternate = font(parts[1], weight)
    for left in ["န့", "န့်"] {
        let (isolated, width) = shape(left, face)
        for right in ["က", " "] {
            for style in [nil, alternate] {
                let (joined, _) = shape(left, face, right, style)
                guard joined.count == isolated.count + 1, joined.dropLast().elementsEqual(isolated),
                      joined.last!.position == CGPoint(x: width, y: 0) else {
                    let delta = (joined.last?.position.x ?? 0) - width
                    let label = style == nil ? "ordinary" : "styled"
                    fputs("Different origins or advance (Δ\(delta)) before \(label) '\(right)' after \(left) in \(parts[0]) at \(weight)\n", stderr)
                    exit(1)
                }
                comparisons += 1
            }
        }
        // Python checks the positioned ink using the outlines of the
        // corresponding slants, including the distance to the lower dot.
        for char in followers {
            let (joined, _) = shape(left, face, String(char), alternate)
            precondition(joined.count == isolated.count + 1 && joined.dropLast().elementsEqual(isolated),
                         "Unexpected shaping at a script and style change")
            print(joined.map { "\($0.id),\($0.position.x),\($0.position.y)" }.joined(separator: " "))
        }
    }
}
print(comparisons)
