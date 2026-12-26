// Print real CoreText runs and read them back through PDFKit without installing fonts.
import CoreText
import Foundation
import PDFKit

let samples = [
    "ᄒᆞᆫ글 ᄒᆞᄂᆞᆯ ᄉᆞᄅᆞᆷ ᄆᆞᆯ〯",
    "ꥵᅨ ᄤᅨ ᄐᆋᇫ ᄽᅡᆶ ᅀᆎᆶ ꥠힰퟋ",
    "ᄒᆞ〮 ᄆᆞᆯ〯 ᄒᆞᆫ〮 한〯",
    "大韓民國 訓民正音 大⼤ 民⺠ 音⾳",
]

func printSample(_ url: URL) -> PDFDocument {
    guard let data = CGDataProvider(url: url as CFURL), let graphics = CGFont(data) else {
        fatalError("Cannot open \(url.path)")
    }
    let font = CTFontCreateWithGraphicsFont(graphics, 32, nil, nil)
    let attributes: [NSAttributedString.Key: Any] = [
        NSAttributedString.Key(kCTFontAttributeName as String): font,
        NSAttributedString.Key(kCTLanguageAttributeName as String): "ko",
    ]
    let output = NSMutableData()
    var box = CGRect(x: 0, y: 0, width: 720, height: 280)
    guard let consumer = CGDataConsumer(data: output),
          let pdf = CGContext(consumer: consumer, mediaBox: &box, nil) else {
        fatalError("Could not start PDF export")
    }
    pdf.beginPDFPage(nil)
    for (i, sample) in samples.enumerated() {
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: sample, attributes: attributes))
        for run in CTLineGetGlyphRuns(line) as! [CTRun] {
            let attrs = CTRunGetAttributes(run) as NSDictionary
            let used = attrs[kCTFontAttributeName] as! CTFont
            guard CTFontCopyPostScriptName(used) as String == CTFontCopyPostScriptName(font) as String else {
                fatalError("Font fallback in \(url.path) for \(sample)")
            }
        }
        pdf.textPosition = CGPoint(x: 32, y: 224 - i * 59)
        CTLineDraw(line, pdf)
    }
    pdf.endPDFPage()
    pdf.closePDF()
    guard let document = PDFDocument(data: output as Data) else { fatalError("Unreadable PDF") }
    return document
}

guard CommandLine.arguments.count > 1 else { fatalError("Supply Sora KR TTFs or the proof PDF") }
for path in CommandLine.arguments.dropFirst() {
    let url = URL(fileURLWithPath: path)
    let isProof = url.pathExtension.lowercased() == "pdf"
    let doc = isProof ? PDFDocument(url: url)! : printSample(url)
    // Swift String equality normalizes Unicode. Compare the original bytes.
    if !isProof && !(doc.string ?? "").utf8.elementsEqual(samples.joined(separator: "\n").utf8) {
        fatalError("Unexpected PDFKit text in \(path): \(doc.string ?? "")")
    }
    var terms = ["ᄒᆞᆫ글", "ᄆᆞᆯ〯", "ꥠힰퟋ", "大韓民國", "訓民正音"]
    if isProof { terms.append("나랏〮말〯ᄊᆞ미") }
    for term in terms {
        let hits = doc.findString(term, withOptions: .literal)
        guard hits.contains(where: { ($0.string ?? "").utf8.elementsEqual(term.utf8) }) else {
            fatalError("Cannot select \(term) in \(path)")
        }
    }
    print("Passed PDFKit text and selections in \(url.lastPathComponent)")
}
