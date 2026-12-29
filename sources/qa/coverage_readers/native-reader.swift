// Request Sora privately at 1000 points to compare one point per design unit.
// Input is a list of language tags and literal UTF-8 strings, separated by tabs.
import Foundation
import CoreText

let key = NSNumber(value: 0x77676874)
var samples = [[Substring]]()
while let row = readLine() { samples.append(row.split(separator: "\t", maxSplits: 1)) }
let requested = CommandLine.arguments[1].split(separator: ",").compactMap { Int($0) }
for arg in CommandLine.arguments.dropFirst(2) {
    let url = URL(fileURLWithPath: arg)
    let cg = CGFont(CGDataProvider(url: url as CFURL)!)!
    let base = CTFontCreateWithGraphicsFont(cg, 1000, nil, nil)
    let weights = CTFontCopyVariationAxes(base) != nil ? requested : [0]
    for weight in weights {
        let desc = CTFontDescriptorCreateWithAttributes([kCTFontVariationAttribute: [key: weight]] as CFDictionary)
        let font = weight == 0 ? base : CTFontCreateCopyWithAttributes(base, 0, nil, desc)
        let name = CTFontCopyPostScriptName(font) as String
        let head = CTFontCopyTable(font, 0x68656164, []) as Data?
        let variation = ((CTFontCopyVariation(font) as NSDictionary?)?[key] as? NSNumber)?.intValue ?? 400
        if weight > 0 && weight != variation { fatalError("Axis mismatch") }
        for parts in samples {
            let attr: [NSAttributedString.Key: Any] = [
                NSAttributedString.Key(kCTLanguageAttributeName as String): String(parts[0]),
                NSAttributedString.Key(kCTFontAttributeName as String): font,
            ]
            let line = CTLineCreateWithAttributedString(NSAttributedString(string: String(parts[1]), attributes: attr))
            var substitutes = Set<String>(), items = [String](), lo = 0.0, hi = 0.0
            for run in CTLineGetGlyphRuns(line) as! [CTRun] {
                let attrs = CTRunGetAttributes(run) as NSDictionary
                let used = attrs[kCTFontAttributeName] as! CTFont
                let count = CTRunGetGlyphCount(run)
                if count == 0 { continue }
                if CTFontCopyPostScriptName(used) as String != name || CTFontCopyTable(used, 0x68656164, []) as Data? != head {
                    substitutes.insert(CTFontCopyPostScriptName(used) as String)
                }
                var ids = [CGGlyph](repeating: 0, count: count)
                var points = [CGPoint](repeating: .zero, count: count)
                var rects = [CGRect](repeating: .zero, count: count)
                CTRunGetGlyphs(run, CFRange(), &ids)
                CTRunGetPositions(run, CFRange(), &points)
                CTFontGetBoundingRectsForGlyphs(used, .horizontal, &ids, &rects, count)
                for i in ids.indices {
                    lo = min(lo, points[i].y + rects[i].minY)
                    hi = max(hi, points[i].y + rects[i].maxY)
                    items.append("\(ids[i]),\(Int(points[i].x.rounded())),\(Int(points[i].y.rounded()))")
                }
            }
            let fallback = substitutes.isEmpty ? "-" : substitutes.sorted().joined(separator: ",")
            print("\(fallback) \(Int(lo.rounded())) \(Int(hi.rounded())) \(items.joined(separator: " "))")
        }
    }
}
