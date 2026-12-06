import Foundation

@main
struct AlertTests {
    static func main() throws {
        var p = AlertPolicy()
        func check(_ value: Bool) { precondition(value) }

        // Ordinary descent: one warning per level, never twice.
        check(p.consume(window: "300", remaining: 21) == AlertPolicy.Outcome())
        check(p.consume(window: "300", remaining: 20).warning == 20)
        check(p.consume(window: "300", remaining: 19) == AlertPolicy.Outcome())
        check(p.consume(window: "300", remaining: 10).warning == 10)
        check(p.consume(window: "300", remaining: 5) == AlertPolicy.Outcome())

        // The reported bug: repeated samples at the same level stayed silent
        // here, but the old reset-timestamp keying re-fired once a minute.
        check(p.consume(window: "300", remaining: 5) == AlertPolicy.Outcome())
        check(p.consume(window: "300", remaining: 5) == AlertPolicy.Outcome())

        // Survives relaunch.
        p = try JSONDecoder().decode(AlertPolicy.self, from: JSONEncoder().encode(p))
        check(p.consume(window: "300", remaining: 5) == AlertPolicy.Outcome())

        // Refilling above a level re-arms it and reports a cycle boundary.
        check(p.consume(window: "300", remaining: 30) == AlertPolicy.Outcome(warning: nil, refilled: true))
        check(p.consume(window: "300", remaining: 20).warning == 20)
        check(p.consume(window: "300", remaining: 9).warning == 10)

        // Independent windows keep independent state.
        check(p.consume(window: "10080", remaining: 9).warning == 10)
        check(p.consume(window: "10080", remaining: 9) == AlertPolicy.Outcome())

        // Invalid samples never fire and never corrupt state.
        check(p.consume(window: "x", remaining: .nan) == AlertPolicy.Outcome())
        check(p.consume(window: "x", remaining: -1) == AlertPolicy.Outcome())
        check(p.consume(window: "x", remaining: 101) == AlertPolicy.Outcome())

        // A jump from 21% to 9% is one urgent warning, not two stacked ones.
        var q = AlertPolicy()
        check(q.consume(window: "300", remaining: 21) == AlertPolicy.Outcome())
        check(q.consume(window: "300", remaining: 9).warning == 10)

        print("Alert policy: 18 checks passed (thresholds, repeat silence, relaunch, refill re-arm, independent windows, invalid samples, jump)")
    }
}
