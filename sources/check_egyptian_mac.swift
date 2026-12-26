// Probe a real CoreText line, including font cascade decisions at UTF-16 boundaries.
import AppKit
import CoreGraphics
import CoreText
import Foundation

struct Sample: Decodable {
    var text: String
    var rtl: Bool
}

struct Result: Encodable {
    var advance: Double
    var glyphs: [[Double]]
}

let url = URL(fileURLWithPath: CommandLine.arguments[1]) as CFURL
guard let provider = CGDataProvider(url: url), let face = CGFont(provider) else {
    fatalError("Cannot open Egyptian font")
}
let privateFont = CTFontCreateWithGraphicsFont(face, 1000, nil, nil)
let family = CTFontCopyPostScriptName(privateFont)
let font: CTFont
if CommandLine.arguments.contains("--registered") {
    // Process scope exercises family matching without installing a system font.
    guard CTFontManagerRegisterFontsForURL(url, .process, nil) else {
        fatalError("Cannot register \(family) in the test process")
    }
    font = CTFontCreateWithName(family, 1000, nil)
} else {
    font = privateFont
}

func measure(_ sample: Sample) -> Result {
    var attributes: [NSAttributedString.Key: Any] = [.font: font]
    if sample.rtl {
        let override = Int(CTWritingDirection.rightToLeft.rawValue) | NSWritingDirectionFormatType.override.rawValue
        attributes[.writingDirection] = [override]
    }
    let source = NSAttributedString(string: sample.text, attributes: attributes)
    let line = CTLineCreateWithAttributedString(source)
    var glyphs: [[Double]] = []
    for run in CTLineGetGlyphRuns(line) as! [CTRun] {
        let actual = (CTRunGetAttributes(run) as NSDictionary)[kCTFontAttributeName] as! CTFont
        let name = CTFontCopyPostScriptName(actual) as String
        let start = CTRunGetStringRange(run).location
        guard name == family as String else {
            fatalError("Unexpected \(name) at UTF-16 offset \(start) in \(sample.text)")
        }
        let n = CTRunGetGlyphCount(run)
        let all = CFRange(location: 0, length: n)
        var ids = [CGGlyph](repeating: 0, count: n)
        var positions = [CGPoint](repeating: .zero, count: n)
        CTRunGetGlyphs(run, all, &ids)
        CTRunGetPositions(run, all, &positions)
        for (glyph, point) in zip(ids, positions) {
            guard glyph != 0 else { fatalError("Missing glyph in \(sample.text)") }
            glyphs.append([Double(glyph), Double(point.x), Double(point.y)])
        }
    }
    return Result(advance: CTLineGetTypographicBounds(line, nil, nil, nil), glyphs: glyphs)
}

let samples = try JSONDecoder().decode([Sample].self, from: FileHandle.standardInput.readDataToEndOfFile())
FileHandle.standardOutput.write(try JSONEncoder().encode(samples.map(measure)))
