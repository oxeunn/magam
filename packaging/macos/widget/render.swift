// Draws each widget at its macOS size from the real widget.json, to look at without the gallery.
//
//     packaging/macos/widget/render.sh OUT_DIR
import AppKit
import SwiftUI
import WidgetKit

@MainActor
func save<V: View>(_ view: V, width: CGFloat, height: CGFloat, to path: String) {
    let framed = view.padding(16).frame(width: width, height: height).background(Color(nsColor: .windowBackgroundColor))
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
        let entry = load(at: [.now])[0]
        save(CalendarView(entry: entry, family: .systemLarge), width: 364, height: 382, to: "\(out)/calendar-large.png")
        save(CalendarView(entry: entry, family: .systemMedium), width: 364, height: 170, to: "\(out)/calendar-medium.png")
        save(ListView(entry: entry, family: .systemSmall), width: 170, height: 170, to: "\(out)/list-small.png")
        print("rendered \(entry.deadlines.count) deadlines into \(out)")
    }
}
