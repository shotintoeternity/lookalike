// What Core Text, Apple's own text engine, draws in Mac and iPhone apps such as Notes, Mail and TextEdit.
//   swiftc tests/engine/coretext.swift -o coretext && ./coretext build/engine result.json
// For the iPhone: swiftc -sdk "$(xcrun --sdk iphonesimulator --show-sdk-path)" -target arm64-apple-ios18.0-simulator ... then xcrun simctl spawn booted
import CoreText
import Foundation

let dir = URL(fileURLWithPath: CommandLine.arguments[1])
let data = try! JSONSerialization.jsonObject(with: Data(contentsOf: dir.appendingPathComponent("data.json"))) as! [String: Any]
let samples = (data["samples"] as! [[Any]]).map { $0[1] as! String }
let wider = (data["wider"] as! NSNumber).doubleValue

func marks(_ font: CTFont, _ text: String) -> Int {
    let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: [NSAttributedString.Key(kCTFontAttributeName as String): font]))
    var count = 0
    for run in CTLineGetGlyphRuns(line) as! [CTRun] {
        var advances = [CGSize](repeating: .zero, count: CTRunGetGlyphCount(run))
        CTRunGetAdvances(run, CFRange(location: 0, length: 0), &advances)
        count += advances.filter { $0.width > wider * 0.9 }.count  // no ordinary glyph is this wide
    }
    return count
}

var out: [[[Int]]] = []
for f in data["fonts"] as! [[String: Any]] {
    let fonts = ["block", "label"].map { kind -> CTFont in
        let url = dir.appendingPathComponent("\(f["name"]!)-\(kind)\(f["suffix"]!)")
        let descriptor = (CTFontManagerCreateFontDescriptorsFromURL(url as CFURL) as! [CTFontDescriptor])[0]
        return CTFontCreateWithFontDescriptor(descriptor, CGFloat((f["upem"] as! NSNumber).doubleValue), nil)
    }
    out.append(samples.map { t in fonts.map { marks($0, t) } })
}
try! JSONSerialization.data(withJSONObject: out).write(to: URL(fileURLWithPath: CommandLine.arguments[2]))
