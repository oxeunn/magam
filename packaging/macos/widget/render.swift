// Draws each widget at its macOS size, to look at without the gallery. Reads the real
// widget.json, or the file given after the output folder.
//
//     packaging/macos/widget/render.sh OUT_DIR [widget.json]
import AppKit
import SwiftUI
import WidgetKit

@MainActor
func save<V: View>(_ view: V, width: CGFloat, height: CGFloat, to path: String) {
    let framed = view.padding(16).frame(width: width, height: height).background(Color(nsColor: .windowBackgroundColor))
        .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(Color.black.opacity(0.1)))
    let renderer = ImageRenderer(content: framed)
    renderer.scale = 2
    guard let image = renderer.nsImage, let tiff = image.tiffRepresentation,
          let png = NSBitmapImageRep(data: tiff)?.representation(using: .png, properties: [:]) else { fatalError("render failed") }
    try! png.write(to: URL(fileURLWithPath: path))
}

@main
struct Render {
    @MainActor
    static func main() {
        let out = CommandLine.arguments[1]
        let entry = load(at: [.now], from: CommandLine.arguments.count > 2 ? URL(fileURLWithPath: CommandLine.arguments[2]) : dataFile())[0]
        save(CalendarView(entry: entry, family: .systemLarge), width: 364, height: 382, to: "\(out)/calendar-large.png")
        save(CalendarView(entry: entry, family: .systemMedium), width: 364, height: 170, to: "\(out)/calendar-medium.png")
        save(ListView(entry: entry, family: .systemSmall), width: 170, height: 170, to: "\(out)/list-small.png")
        print("rendered \(entry.deadlines.count) deadlines into \(out)")
    }
}
