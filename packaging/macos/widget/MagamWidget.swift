// The Magam widgets: the next deadlines as a list, and this month as a calendar. Both read
// widget.json, which the app writes into its data folder, and work out the days themselves,
// so they stay right on days the app is not opened.
import OSLog
import SwiftUI
import WidgetKit

private let log = Logger(subsystem: "io.github.oxeunn.magam.widget", category: "widget")
private let kst: Calendar = {
    var calendar = Calendar(identifier: .gregorian)
    calendar.timeZone = TimeZone(identifier: "Asia/Seoul")!
    calendar.locale = Locale(identifier: "ko_KR")
    return calendar
}()

struct Deadline: Decodable, Hashable {
    let when: Date
    let venue: String
    let label: String
    let kind: String

    /// What a calendar cell has room for: "RSS" for "RSS 2027", the event's own name otherwise.
    var short: String {
        let words = venue.split(separator: " ")
        if let last = words.last, Int(last) != nil, words.count > 1 { return words.dropLast().joined(separator: " ") }
        return venue.isEmpty ? label : venue
    }

    /// The app's colour for each kind of date.
    var color: Color {
        switch kind {
        case "submission": Color(red: 0.79, green: 0.18, blue: 0.09)
        case "registration": Color(red: 0.14, green: 0.35, blue: 0.55)
        case "camera-ready": Color(red: 0.66, green: 0.42, blue: 0.07)
        case "track": Color(red: 0.12, green: 0.48, blue: 0.48)
        case "other": Color(red: 0.18, green: 0.36, blue: 0.31)
        default: Color.gray
        }
    }
}

struct Snapshot: Decodable {
    let deadlines: [Deadline]
}

struct Entry: TimelineEntry {
    let date: Date
    let deadlines: [Deadline]  // sorted, past ones of this month included
    let problem: String?

    var upcoming: [Deadline] { deadlines.filter { $0.when >= date } }
}

/// The real home folder: inside the sandbox NSHomeDirectory() is the widget's container.
func dataFile() -> URL {
    let home = getpwuid(getuid()).flatMap { $0.pointee.pw_dir.map { String(cString: $0) } } ?? NSHomeDirectory()
    return URL(fileURLWithPath: home).appendingPathComponent("Library/Application Support/Magam/widget.json")
}

func load(at dates: [Date], from file: URL = dataFile()) -> [Entry] {
    do {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        let deadlines = try decoder.decode(Snapshot.self, from: Data(contentsOf: file)).deadlines.sorted { $0.when < $1.when }
        log.notice("read \(deadlines.count) deadlines")
        return dates.map { Entry(date: $0, deadlines: deadlines, problem: nil) }
    } catch {
        log.error("could not read widget.json: \(error.localizedDescription, privacy: .public)")
        return dates.map { Entry(date: $0, deadlines: [], problem: "Magam 을 한 번 열어 주세요") }
    }
}

/// Days from today to the deadline, both read in KST, as the app counts them.
private func daysLeft(_ when: Date, from now: Date) -> Int {
    kst.dateComponents([.day], from: kst.startOfDay(for: now), to: kst.startOfDay(for: when)).day ?? 0
}

struct Provider: TimelineProvider {
    func placeholder(in context: Context) -> Entry {
        Entry(date: .now, deadlines: [], problem: nil)
    }

    func getSnapshot(in context: Context, completion: @escaping (Entry) -> Void) {
        completion(load(at: [.now])[0])
    }

    func getTimeline(in context: Context, completion: @escaping (Timeline<Entry>) -> Void) {
        // One entry per KST midnight for a week, so D-days and the month turn over without the app.
        let now = Date.now
        let midnights = (1...7).compactMap { kst.date(byAdding: .day, value: $0, to: kst.startOfDay(for: now)) }
        completion(Timeline(entries: load(at: [now] + midnights), policy: .after(midnights.last ?? now.addingTimeInterval(86400))))
    }
}

// MARK: - List

struct Row: View {
    let deadline: Deadline
    let now: Date

    var body: some View {
        let days = daysLeft(deadline.when, from: now)
        HStack(alignment: .firstTextBaseline, spacing: 8) {
            Text(days == 0 ? "D-day" : "D-\(days)")
                .font(.system(.headline, design: .rounded).monospacedDigit())
                .foregroundStyle(days <= 7 ? Color.red : Color.primary)
                .frame(minWidth: 44, alignment: .leading)
            VStack(alignment: .leading, spacing: 0) {
                Text(deadline.venue.isEmpty ? deadline.label : deadline.venue).font(.subheadline.weight(.semibold)).lineLimit(1)
                if !deadline.venue.isEmpty {  // an event of your own may have no venue: its name is already above
                    Text(deadline.label).font(.caption).foregroundStyle(.secondary).lineLimit(1)
                }
            }
        }
    }
}

struct DeadlineList: View {
    let entry: Entry
    let count: Int

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            if let problem = entry.problem {
                Text(problem).font(.caption)
            } else if entry.upcoming.isEmpty {
                Text("다가오는 마감이 없습니다").font(.caption)
            } else {
                ForEach(entry.upcoming.prefix(count), id: \.self) { Row(deadline: $0, now: entry.date) }
            }
            Spacer(minLength: 0)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}

struct ListView: View {
    let entry: Entry
    let family: WidgetFamily

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("마감").font(.caption.weight(.bold)).foregroundStyle(.secondary)
            DeadlineList(entry: entry, count: family == .systemLarge ? 7 : 3)
        }
        .containerBackground(.background, for: .widget)
    }
}

// MARK: - Calendar

/// This month in KST: leading blanks for the weekdays before the 1st, then each day.
struct Month {
    let title: String
    let days: [Date?]
    let byDay: [Int: [Deadline]]

    init(containing now: Date, deadlines: [Deadline]) {
        let start = kst.dateInterval(of: .month, for: now)!.start
        let count = kst.range(of: .day, in: .month, for: start)!.count
        let blanks = kst.component(.weekday, from: start) - 1  // the week starts on Sunday, as in the app
        title = "\(kst.component(.year, from: start))년 \(kst.component(.month, from: start))월"
        days = Array(repeating: nil, count: blanks) + (0..<count).map { kst.date(byAdding: .day, value: $0, to: start) }
        byDay = Dictionary(grouping: deadlines.filter { kst.isDate($0.when, equalTo: start, toGranularity: .month) }) {
            kst.component(.day, from: $0.when)
        }
    }

    var weeks: [[Date?]] {
        stride(from: 0, to: days.count, by: 7).map { Array(days[$0..<min($0 + 7, days.count)]) + Array(repeating: nil, count: max(0, $0 + 7 - days.count)) }
    }
}

struct DayCell: View {
    let day: Date?
    let month: Month
    let now: Date
    let labels: Bool  // room for venue names (large), or a dot per date (medium)

    var body: some View {
        if let day {
            let number = kst.component(.day, from: day)
            let dates = month.byDay[number] ?? []
            let today = kst.isDate(day, inSameDayAs: now)
            let weekday = kst.component(.weekday, from: day)
            VStack(alignment: labels ? .leading : .center, spacing: 1) {
                Text("\(number)")
                    .font(.system(size: labels ? 11 : 10, weight: today ? .bold : .regular).monospacedDigit())
                    .foregroundStyle(today ? Color.white : weekday == 1 ? Color.red : weekday == 7 ? Color.blue : Color.primary)
                    .padding(.horizontal, today ? 4 : 0)
                    .background(today ? Capsule().fill(Color.red) : nil)
                if labels {
                    ForEach(dates.prefix(2), id: \.self) { d in
                        Text(d.short)
                            .font(.system(size: 9, weight: .medium))
                            .lineLimit(1)
                            .padding(.horizontal, 2)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .background(d.color.opacity(0.18))
                            .overlay(alignment: .leading) { Rectangle().fill(d.color).frame(width: 2) }
                    }
                    if dates.count > 2 { Text("+\(dates.count - 2)").font(.system(size: 8)).foregroundStyle(.secondary) }
                } else {
                    HStack(spacing: 2) {
                        ForEach(dates.prefix(3), id: \.self) { Circle().fill($0.color).frame(width: 4, height: 4) }
                    }
                    .frame(height: 4)
                }
                Spacer(minLength: 0)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: labels ? .topLeading : .top)
            .opacity(day < kst.startOfDay(for: now) ? 0.45 : 1)
        } else {
            Color.clear
        }
    }
}

struct MonthGrid: View {
    let month: Month
    let now: Date
    let labels: Bool

    var body: some View {
        VStack(spacing: labels ? 2 : 1) {
            HStack(spacing: 2) {
                ForEach(Array("일월화수목금토"), id: \.self) {
                    Text(String($0)).font(.system(size: 9)).foregroundStyle(.secondary).frame(maxWidth: .infinity, alignment: labels ? .leading : .center)
                }
            }
            ForEach(Array(month.weeks.enumerated()), id: \.offset) { _, week in
                HStack(spacing: 2) {
                    ForEach(Array(week.enumerated()), id: \.offset) { _, day in DayCell(day: day, month: month, now: now, labels: labels) }
                }
                .frame(maxHeight: .infinity)
                if labels { Divider() }
            }
        }
    }
}

struct CalendarView: View {
    let entry: Entry
    let family: WidgetFamily

    var body: some View {
        let month = Month(containing: entry.date, deadlines: entry.deadlines)
        Group {
            if family == .systemLarge {
                VStack(alignment: .leading, spacing: 4) {
                    Text(month.title).font(.headline)
                    MonthGrid(month: month, now: entry.date, labels: true)
                }
            } else {
                HStack(alignment: .top, spacing: 12) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(month.title).font(.caption.weight(.bold))
                        MonthGrid(month: month, now: entry.date, labels: false)
                    }
                    .frame(maxWidth: .infinity)
                    DeadlineList(entry: entry, count: 3).frame(maxWidth: .infinity)
                }
            }
        }
        .containerBackground(.background, for: .widget)
    }
}

// MARK: - Widgets

/// Hands the widget's size to a view, so the views themselves can be drawn at any size (render.swift).
struct SizedFor<Content: View>: View {
    @Environment(\.widgetFamily) private var family
    let content: (WidgetFamily) -> Content

    var body: some View { content(family) }
}

struct DeadlineListWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "MagamDeadlines", provider: Provider()) { entry in SizedFor { ListView(entry: entry, family: $0) } }
            .configurationDisplayName("다가오는 마감")
            .description("관심 학회의 다음 마감과 D-day")
            .supportedFamilies([.systemSmall, .systemMedium, .systemLarge])
    }
}

struct CalendarWidget: Widget {
    var body: some WidgetConfiguration {
        StaticConfiguration(kind: "MagamCalendar", provider: Provider()) { entry in SizedFor { CalendarView(entry: entry, family: $0) } }
            .configurationDisplayName("마감 캘린더")
            .description("이번 달 달력에 마감을 표시합니다")
            .supportedFamilies([.systemMedium, .systemLarge])
    }
}

#if !RENDER
@main
#endif
struct MagamWidgets: WidgetBundle {
    var body: some Widget {
        DeadlineListWidget()
        CalendarWidget()
    }
}
