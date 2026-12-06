import Foundation

/// Per-window quota state for one status item.
///
/// Deliberately timestamp-free. The server's reset time jitters by a second or
/// two between polls, and keying remembered state on it made every poll look
/// like a fresh cycle — so the same 20%/10% warning re-fired once a minute.
/// The only durable truth is the remaining percentage, so a level re-arms when
/// the quota climbs back above it. That is also exactly when a new cycle
/// begins, which lets one policy drive both the warnings and the reset notice.
struct AlertPolicy: Codable {
    /// Warning levels, highest first. The lowest newly crossed level wins, so a
    /// jump from 21% to 9% produces one urgent warning rather than two.
    static let levels = [20, 10]

    struct Outcome: Equatable {
        /// Lowest level crossing this poll, or nil when nothing is due.
        var warning: Int?
        /// The quota climbed back up: a cycle boundary passed.
        var refilled = false
    }

    private var announced: [String: Set<Int>] = [:]

    /// Windows being tracked; surfaced in the menu-bar health receipt.
    var windowCount: Int { announced.count }

    mutating func consume(window: String, remaining: Double) -> Outcome {
        guard remaining.isFinite, (0...100).contains(remaining) else { return Outcome() }
        let previous = announced[window] ?? []
        // Anything already reported stays reported until the quota climbs back
        // above it; only then does it become armed again.
        let stillLow = previous.filter { remaining <= Double($0) }
        let due = Self.levels.filter { remaining <= Double($0) && !stillLow.contains($0) }
        announced[window] = stillLow.union(due)
        return Outcome(
            warning: due.min(),
            refilled: previous.contains { remaining > Double($0) } && due.isEmpty
        )
    }
}
