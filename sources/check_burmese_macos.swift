// Shape the given lines in each private face at one point per design unit.
import CoreText
import Foundation

var samples = [String]()
while let line = readLine() { samples.append(line) }
for path in CommandLine.arguments.dropFirst() {
    let url = URL(fileURLWithPath: path)
    guard let data = CGDataProvider(url: url as CFURL), let graphicsFont = CGFont(data) else {
        fatalError("Cannot open \(path)")
    }
    let font = CTFontCreateWithGraphicsFont(graphicsFont, 1000, nil, nil)
    let attrs: [NSAttributedString.Key: Any] = [
        NSAttributedString.Key(kCTFontAttributeName as String): font,
        NSAttributedString.Key(kCTLanguageAttributeName as String): "my",
    ]
    for sample in samples {
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: sample, attributes: attrs))
        var cells = [String]()
        for run in CTLineGetGlyphRuns(line) as! [CTRun] {
            let attributes = CTRunGetAttributes(run) as NSDictionary
            let used = attributes[kCTFontAttributeName] as! CTFont
            guard CTFontCopyPostScriptName(used) as String == CTFontCopyPostScriptName(font) as String else {
                fatalError("Font fallback in \(path) for \(sample)")
            }
            let count = CTRunGetGlyphCount(run)
            let all = CFRangeMake(0, count)
            var ids = [CGGlyph](repeating: 0, count: count)
            var positions = [CGPoint](repeating: .zero, count: count)
            CTRunGetGlyphs(run, all, &ids)
            CTRunGetPositions(run, all, &positions)
            for i in ids.indices {
                cells.append("\(ids[i]),\(positions[i].x),\(positions[i].y)")
            }
        }
        print(cells.joined(separator: " "))
    }
}
