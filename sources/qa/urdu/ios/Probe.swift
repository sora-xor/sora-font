// Local iOS Simulator checks. The test app uses private files and only loads bundled resources.
import CoreText
import UIKit
import WebKit

private let fonts = Bundle.main.bundleURL.appendingPathComponent("Release")
private let output = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
private let samples = [
    "نیلا آسمان", "ٹھنڈی ہوا چل رہی ہے۔", "کاغذ کی کشتیاں", "یہ چھوٹے بچے کہاں جا رہے ہیں؟",
    "اردو میں ۱۲۳", "مخلوط ۴۹۸ اور Sora 123", "پِ", "گُھٹْنے", "اللّٰہِ", "بِسْمِ اللّٰہِ الرَّحْمٰنِ الرَّحِیْمِ",
    "گُھٹْنے، کُتّے، سِکّہ، مُسْتَقْبِل، مُتَّحِد، خُشْک، زِنْدَگی، مُسَلْسَل", "پپپپپپپپپپپپپپپپ", "۰۱۲۳۴۵۶۷۸۹",
    "چاند، چائے، گلاب، پڑھائی، لڑکیاں", "مُسَلْسَل", "مسلسل", "لا", "پاکستان میں خوش آمدید",
    "آتشیں، آئینہ، آئیے، آٹا", "پٍ", "فُّببب"
]

private let edits = [("Tall","گُھٹْنے"), ("Low","پِ"), ("Stack","اللّٰہِ"), ("Cascade","مُسَلْسَل")]
private let queries = [("ur-PK", "ur", "نیلا آسمان"), ("ar", "ar", "سماء صافية"),
                       ("en", "en", "Sora"), ("uk", "uk", "Київ")]

private struct Reference {
    var widths = [CGFloat]()
    var heights = [String: CGFloat]()
}

private struct Failure: Error { let message: String }
private func check(_ condition: Bool, _ message: String) throws {
    if !condition { throw Failure(message: message) }
}

private struct Run {
    var glyphs: [CGGlyph] = []
    var rise: [CGFloat] = []
    var ink = CGRect.null
    var advance = 0.0
}

private func shape(_ font: CTFont, _ text: String, _ language: String?) throws -> Run {
    var attrs = [NSAttributedString.Key(kCTFontAttributeName as String): font as Any]
    if let language { attrs[NSAttributedString.Key(kCTLanguageAttributeName as String)] = language }
    let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attrs))
    var result = Run()
    result.advance = CTLineGetTypographicBounds(line, nil, nil, nil)
    for run in CTLineGetGlyphRuns(line) as! [CTRun] {
        let count = CTRunGetGlyphCount(run)
        let actual = (CTRunGetAttributes(run) as NSDictionary)[kCTFontAttributeName] as! CTFont
        try check(CTFontCopyPostScriptName(actual) as String == CTFontCopyPostScriptName(font) as String,
                  "Fallback \(CTFontCopyPostScriptName(actual)) in \(text)")
        var ids = [CGGlyph](repeating: 0, count: count)
        var pos = [CGPoint](repeating: .zero, count: count)
        CTRunGetGlyphs(run, CFRangeMake(0, count), &ids)
        CTRunGetPositions(run, CFRangeMake(0, count), &pos)
        try check(!ids.contains(0), "Missing glyph in \(text)")
        var bounds = [CGRect](repeating: .zero, count: count)
        CTFontGetBoundingRectsForGlyphs(actual, .horizontal, ids, &bounds, count)
        for (box, origin) in zip(bounds, pos) where !box.isEmpty {
            result.ink = result.ink.union(box.offsetBy(dx: origin.x, dy: origin.y))
        }
        result.glyphs += ids
        result.rise += pos.map(\.y)
    }
    try check(!result.glyphs.isEmpty, "Empty run \(text)")
    return result
}

private func inspect(_ url: URL, reference: inout Reference) throws -> String {
    guard let data = CGDataProvider(url: url as CFURL), let cg = CGFont(data) else {
        throw Failure(message: "Cannot open \(url.lastPathComponent)")
    }
    let font = CTFontCreateWithGraphicsFont(cg, 1000, nil, nil)
    let name = CTFontCopyPostScriptName(font) as String
    try check(name.hasPrefix("SoraUrdu-"), "Wrong family \(name)")
    try check(CTFontGetSymbolicTraits(font).contains(.traitItalic) == url.lastPathComponent.contains("Italic"),
              "Wrong italic flag")
    var result = [String]()
    let variable = url.lastPathComponent.contains("[wght]")
    for weight in variable ? [100, 400, 625, 800] : [0] {
        let face: CTFont
        if variable {
            let axis = NSNumber(value: 0x77676874)
            let desc = CTFontDescriptorCreateCopyWithVariation(CTFontCopyFontDescriptor(font), axis, CGFloat(weight))
            face = CTFontCreateCopyWithAttributes(font, 1000, nil, desc)
            let actual = CTFontCopyVariation(face) as? [NSNumber: NSNumber]
            // Core Text can omit a coordinate set to its default value.
            let axes = CTFontCopyVariationAxes(font) as? [[CFString: Any]]
            let defaultWeight = (axes?.first?[kCTFontVariationAxisDefaultValueKey] as? NSNumber)?.intValue
            try check(defaultWeight == 400 && (actual?[axis]?.intValue ?? defaultWeight) == weight,
                      "Variable weight \(weight) \(String(describing: actual))")
        } else {
            face = font
        }
        let ur = try shape(face, "مسلسل", "ur")
        let ar = try shape(face, "مسلسل", "ar")
        let defaultText = try shape(face, "مسلسل", nil)
        try check(ur.glyphs == defaultText.glyphs && ur.rise == defaultText.rise,
                  "Default shaping should match Urdu")
        try check(ur.glyphs != ar.glyphs && ur.rise.count == 5 && ur.rise[3] - ur.rise[1] >= 50,
                  "Missing Urdu cascade \(ur.rise)")
        try check(ar.rise.allSatisfy { abs($0) < 1 }, "Arabic rise \(ar.rise)")
        if variable && !name.contains("Italic") {
            // Compare the live WOFF2 and the embedded tester to the same TTF in Core Text.
            if weight == 100 { reference.widths = [ur.advance / 10] }
            if weight == 400 { reference.widths.insert(contentsOf: [ur.advance / 10, ar.advance / 10], at: 0) }
            if weight == 800 {
                reference.widths.append(ur.advance / 10)
                for (key, sample) in edits {
                    reference.heights[key] = try shape(face, sample, "ur").ink.height / 1000
                }
            }
        }
        for sample in samples { _ = try shape(face, sample, "ur") }
        result.append("\(name) \(weight) ur \(ur.rise) ar \(ar.rise)")
    }
    return result.joined(separator: "\n")
}

@main
final class App: UIResponder, UIApplicationDelegate {
    func application(_ app: UIApplication, configurationForConnecting session: UISceneSession,
                     options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let config = UISceneConfiguration(name: nil, sessionRole: session.role)
        config.delegateClass = Scene.self
        return config
    }
}

final class Scene: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?
    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions) {
        guard let scene = scene as? UIWindowScene else { return }
        let w = UIWindow(windowScene: scene)
        w.rootViewController = Probe()
        w.makeKeyAndVisible()
        window = w
    }
}

final class Probe: UIViewController, WKNavigationDelegate {
    let web = WKWebView()
    var log = [String]()
    var failures = [String]()
    private var reference = Reference()
    var queryIndex = 0

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = .white
        web.navigationDelegate = self
        web.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(web)
        let area = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            web.leadingAnchor.constraint(equalTo: area.leadingAnchor), web.trailingAnchor.constraint(equalTo: area.trailingAnchor),
            web.topAnchor.constraint(equalTo: area.topAnchor), web.bottomAnchor.constraint(equalTo: area.bottomAnchor)
        ])
        log.append("\(UIDevice.current.systemName) \(UIDevice.current.systemVersion)")
        Task {
            do { try native() } catch { failures.append("Native \(error)") }
            report()
            web.loadFileURL(fonts.appendingPathComponent("Web.html"), allowingReadAccessTo: fonts)
        }
    }

    private func native() throws {
        let fm = FileManager.default
        var count = 0
        for folder in ["variable", "ttf", "otf"] {
            let files = try fm.contentsOfDirectory(at: fonts.appendingPathComponent(folder), includingPropertiesForKeys: nil)
            for file in files where ["otf", "ttf"].contains(file.pathExtension) {
                do {
                    log.append(try inspect(file, reference: &reference))
                    count += 1
                } catch { failures.append("\(folder)/\(file.lastPathComponent) \(error)") }
            }
        }
        log.append("Core Text \(count) files, \(samples.count) samples per instance")
        if count != 34 { failures.append("Expected 34 desktop files") }
        let names = ["Regular","Italic"]
        for (style, file) in zip(names, ["Sora[wght].ttf","Sora-Italic[wght].ttf"]) {
            let url = fonts.appendingPathComponent("variable").appendingPathComponent(file)
            try check(CTFontManagerRegisterFontsForURL(url as CFURL, .process, nil), "Registration \(style)")
            try check(UIFont(name: "SoraUrdu-" + style, size: 28) != nil, "UIFont lookup \(style)")
        }
        let rows = ["نیلا آسمان", "ٹھنڈی ہوا چل رہی ہے۔", "کاغذ کی کشتیاں", "مُسَلْسَل، اُردُو، گُھٹْنے",
                    "اللّٰہِ، قُرآنِ، پِ، فُّببب", "آئیے، آئینہ، آٹا", "۱۲٬۳۴۵٫۶۷ روپے", "اردو میں Sora 123"]
        let image = UIGraphicsImageRenderer(size: CGSize(width: 430, height: 760)).image { context in
            UIColor(white: 0.98, alpha: 1).setFill()
            context.fill(CGRect(x: 0, y: 0, width: 430, height: 760))
            UIColor(red: 0.87, green: 0.12, blue: 0.17, alpha: 1).setFill()
            context.fill(CGRect(x: 0, y: 0, width: 430, height: 70))
            let header = UILabel(frame: CGRect(x: 18,y: 0,width: 394,height: 70))
            header.text = "Sora Urdu"
            header.textColor = .white
            header.font = UIFont(name: "SoraUrdu-Regular", size: 30)
            header.drawText(in: header.frame)
            for (index, line) in rows.enumerated() {
                let label = UILabel()
                label.textAlignment = .right
                label.textColor = .black
                let font = UIFont(name: "SoraUrdu-" + names[index % 2], size: index == 0 ? 43 : 30)!
                label.attributedText = NSAttributedString(string: line,
                    attributes: [.font: font, NSAttributedString.Key(kCTLanguageAttributeName as String): "ur"])
                label.drawText(in: CGRect(x: 18, y: 72 + index * 85, width: 394, height: 85))
            }
        }
        try image.pngData()!.write(to: output.appendingPathComponent("UIKit.png"))
    }

    private func report(done: Bool = false) {
        let data = (log + failures.map { "FAIL \($0)" }).joined(separator: "\n") + "\n"
        try? data.write(to: output.appendingPathComponent("results.txt"), atomically: true, encoding: .utf8)
        if done {
            try? String(failures.count).write(to: output.appendingPathComponent("done"), atomically: true, encoding: .utf8)
        }
    }

    @discardableResult
    private func snapshot(_ title: String) async throws -> UIImage {
        try await Task.sleep(nanoseconds: 250_000_000)
        let image = try await web.takeSnapshot(configuration: nil)
        try image.pngData()!.write(to: output.appendingPathComponent(title + ".png"))
        return image
    }

    // Only the entered sample is white inside the red, guide-free stage.
    // Comparing visible rows to positioned glyph bounds catches clipping even
    // when WebKit's canvas metrics omit the offset of a combining mark.
    private func checkInk(_ key: String, _ image: UIImage, _ geometry: Any?) throws {
        guard let values = geometry as? [NSNumber], values.count == 3, let raw = image.cgImage,
              let emHeight = reference.heights[key] else { throw Failure(message: "No stage geometry") }
        let scale = CGFloat(raw.width) / web.bounds.width
        let stage = CGRect(x: 0, y: CGFloat(values[0].doubleValue) * scale,
                           width: CGFloat(raw.width), height: CGFloat(values[1].doubleValue) * scale)
        guard let crop = raw.cropping(to: stage),
              let ctx = CGContext(data: nil, width: crop.width, height: crop.height, bitsPerComponent: 8,
                                  bytesPerRow: 4 * crop.width, space: CGColorSpaceCreateDeviceRGB(),
                                  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue),
              let pixels = ctx.data?.assumingMemoryBound(to: UInt8.self)
        else { throw Failure(message: "Missing screenshot pixels") }
        ctx.draw(crop, in: CGRect(x: 0, y: 0, width: crop.width, height: crop.height))
        let hasInk = { (row: Int) in
            (0..<crop.width).contains { x in pixels[4 * (row * crop.width + x) + 1] > 180 }
        }
        let rows = 0..<crop.height
        let top = rows.first(where: hasInk) ?? crop.height
        let bottom = rows.last(where: hasInk) ?? -1
        let actual = CGFloat(bottom - top + 1)
        let expected = emHeight * CGFloat(values[2].doubleValue) * scale
        log.append("\(key) ink \(actual) px, Core Text \(expected) px")
        if abs(actual - expected) > max(5, expected * 0.025) {
            failures.append("Check clipped marks in \(key).png")
        }
    }

    private func checkQuery() async throws {
        let (query, lang, sample) = queries[queryIndex]
        let details = try await web.callAsyncJavaScript("""
            await document.fonts.ready;
            const field = document.getElementById('text');
            if (field.lang !== lang || field.value !== sample || field.scrollWidth > field.clientWidth + 1)
                throw Error('Unexpected sample '+field.lang+' '+field.value);
            return JSON.stringify([location.search,field.lang,field.value,getComputedStyle(field).fontSize]);
            """, arguments: ["lang": lang, "sample": sample], in: nil, contentWorld: .page)
        log.append("Query \(String(describing: details))")
        try await snapshot("Query-" + query)
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        let first = webView.url?.lastPathComponent == "Web.html"
        let extra = webView.url?.query != nil
        Task {
            do {
                if extra {
                    try await checkQuery()
                } else {
                    let code = try String(contentsOf: fonts.appendingPathComponent(first ? "Web.js" : "Tester.js"), encoding: .utf8)
                    let result = try await web.callAsyncJavaScript(code, arguments: ["nativeWidths": reference.widths], in: nil, contentWorld: .page)
                    log.append("WebKit \(String(describing: result))")
                    try await snapshot(first ? "WebKit" : "Offline")
                }
                if !first && !extra {
                    for (key, sample) in edits {
                        let geometry = try await web.callAsyncJavaScript("""
                            const field = document.getElementById('text');
                            field.value = sample;
                            field.dispatchEvent(new Event('input', {bubbles:true}));
                            await document.fonts.ready;
                            const stage = document.getElementById('stage').getBoundingClientRect();
                            return [stage.top,stage.height,parseFloat(getComputedStyle(field).fontSize)];
                            """, arguments:["sample":sample], in:nil, contentWorld:.page)
                        let image = try await snapshot(key)
                        try checkInk(key, image, geometry)
                    }
                }
            } catch { failures.append("WebKit \(webView.url?.lastPathComponent ?? "") \(error as NSError)") }
            if extra { queryIndex += 1 }
            report(done: queryIndex == queries.count)
            let tester = fonts.appendingPathComponent("Sora-Urdu.html")
            if first { web.loadFileURL(tester, allowingReadAccessTo: fonts) }
            else if queryIndex < queries.count {
                let url = tester.appending(queryItems: [URLQueryItem(name: "lang", value: queries[queryIndex].0)])
                web.loadFileURL(url, allowingReadAccessTo: fonts)
            }
        }
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        failures.append("Navigation \(error)")
        report(done: true)
    }
}
