import AppKit

struct QuotaWindow: Decodable {
    let remaining: Double
    let minutes: Int?
    let reset: Double?
    var label: String {
        switch minutes {
        case 300: return "5 小時"
        case 10080: return "每週"
        case .some(let n): return "\(n) 分鐘"
        case .none: return "額度"
        }
    }
}
struct Usage: Decodable {
    let windows: [QuotaWindow]?
    let updated: Double?
    let error: String?
}

private struct AlertPresentation {
    let title: String
    let text: String
    let urgent: Bool
}

private final class AlertPopoverViewController: NSViewController {
    private let alertTitle: String
    private let message: String
    private let urgent: Bool
    private weak var dismissTarget: AnyObject?
    private let dismissAction: Selector

    init(title: String, message: String, urgent: Bool, dismissTarget: AnyObject, dismissAction: Selector) {
        self.alertTitle = title
        self.message = message
        self.urgent = urgent
        self.dismissTarget = dismissTarget
        self.dismissAction = dismissAction
        super.init(nibName: nil, bundle: nil)
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) is not supported") }

    override func loadView() {
        let root = NSView(frame: NSRect(x: 0, y: 0, width: 400, height: 184))
        let title = NSTextField(labelWithString: alertTitle)
        title.frame = NSRect(x: 20, y: 142, width: 360, height: 25)
        title.font = .systemFont(ofSize: 17, weight: .bold)
        title.textColor = urgent ? .systemRed : .systemOrange

        let body = NSTextField(wrappingLabelWithString: message)
        body.frame = NSRect(x: 20, y: 48, width: 360, height: 82)
        body.font = .systemFont(ofSize: 13)
        body.textColor = .labelColor

        let button = NSButton(title: "知道了", target: dismissTarget, action: dismissAction)
        button.frame = NSRect(x: 280, y: 12, width: 100, height: 30)
        button.bezelStyle = .rounded
        button.keyEquivalent = "\r"

        root.addSubview(title)
        root.addSubview(body)
        root.addSubview(button)
        view = root
    }
}

final class UsageMenu: NSObject, NSApplicationDelegate, NSMenuDelegate {
    private var item: NSStatusItem!
    private var timer: Timer?
    private var usage: Usage?
    private var busy = false
    private var menuOpen = false
    private var error: String?
    private var lastAttempt = Date.distantPast
    private var alertPopover: NSPopover?
    private var pendingAlert: AlertPresentation?
    private var alerts = (UserDefaults.standard.data(forKey: "quotaAlerts")
        .flatMap { try? JSONDecoder().decode(AlertPolicy.self, from: $0) }) ?? AlertPolicy()

    func applicationDidFinishLaunching(_ notification: Notification) {
        item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        item.autosaveName = "CodexUsage"
        item.button?.font = .monospacedDigitSystemFont(ofSize: 12, weight: .medium)
        item.button?.title = "Codex …"
        item.button?.setAccessibilityLabel("Codex 剩餘額度")
        let menu = NSMenu()
        menu.delegate = self
        item.menu = menu
        refresh()
        timer = Timer.scheduledTimer(withTimeInterval: 60, repeats: true) { [weak self] _ in self?.refresh() }
    }

    func refresh() {
        guard !busy else { return }
        busy = true
        lastAttempt = Date()
        DispatchQueue.global(qos: .utility).async {
            let task = Process()
            let pipe = Pipe()
            task.executableURL = URL(fileURLWithPath: "/usr/bin/python3")
            task.arguments = [Bundle.main.resourceURL!.appendingPathComponent("usage.py").path]
            task.standardOutput = pipe
            task.standardError = FileHandle.nullDevice
            var result: Usage?
            do {
                try task.run()
                let data = pipe.fileHandleForReading.readDataToEndOfFile()
                task.waitUntilExit()
                result = try JSONDecoder().decode(Usage.self, from: data)
            } catch { }
            DispatchQueue.main.async {
                self.busy = false
                if let result = result, result.error == nil, result.windows?.isEmpty == false {
                    self.usage = result
                    self.error = nil
                    self.checkAlerts()
                } else {
                    self.error = result?.error ?? "暫時無法讀取，稍後自動重試"
                }
                self.updateTitle()
                if let menu = self.item.menu, self.menuOpen { self.rebuild(menu) }
            }
        }
    }

    private func updateTitle() {
        if let w = usage?.windows?.first {
            if w.remaining <= 0, let reset = w.reset {
                let formatter = DateFormatter()
                formatter.locale = Locale(identifier: "zh_Hant_HK")
                formatter.dateFormat = "M/d HH:mm"
                item.button?.title = "重設 \(formatter.string(from: Date(timeIntervalSince1970: reset)))\(error == nil ? "" : " !")"
            } else {
                item.button?.title = "Codex \(Int(w.remaining))%\(error == nil ? "" : " !")"
            }
        } else { item.button?.title = "Codex --" }
        item.button?.attributedTitle = NSAttributedString(
            string: item.button?.title ?? "Codex --",
            attributes: [.foregroundColor: usage?.windows?.first.map { quotaColor($0.remaining) } ?? NSColor.labelColor,
                         .font: NSFont.monospacedDigitSystemFont(ofSize: 12, weight: .semibold)])
        if let w = usage?.windows?.first, w.remaining <= 0, let reset = w.reset {
            let formatter = DateFormatter()
            formatter.locale = Locale(identifier: "zh_Hant_HK")
            formatter.dateStyle = .full
            formatter.timeStyle = .short
            item.button?.toolTip = "Codex 額度為 0%；重設時間：\(formatter.string(from: Date(timeIntervalSince1970: reset)))\(error == nil ? "" : "（上次更新失敗）")"
        } else {
            item.button?.toolTip = "Codex 剩餘額度；點擊查看重設時間\(error == nil ? "" : "（上次更新失敗）")"
        }
        // Local health receipt contains quota only, never account credentials.
        let folder = FileManager.default.homeDirectoryForCurrentUser
            .appendingPathComponent("Library/Application Support/CodexUsage")
        let state: [String: Any] = [
            "title": item.button?.title ?? "", "visible": item.isVisible,
            "updated": usage?.updated ?? 0, "error": error ?? "",
            "checkedAt": Date().timeIntervalSince1970,
            "version": 5, "alertThresholds": AlertPolicy.levels,
            "alertPresentation": "anchored-popover",
            "alertWindows": alerts.windowCount,
            "alertVisible": alertPopover?.isShown ?? false,
        ]
        if let data = try? JSONSerialization.data(withJSONObject: state) {
            try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            try? data.write(to: folder.appendingPathComponent("status.json"), options: .atomic)
        }
    }

    func menuWillOpen(_ menu: NSMenu) {
        menuOpen = true
        rebuild(menu)
        if Date().timeIntervalSince(lastAttempt) > 30 { refresh() }
    }

    func menuDidClose(_ menu: NSMenu) {
        menuOpen = false
        if let pendingAlert = pendingAlert {
            self.pendingAlert = nil
            showAlert(pendingAlert.text, urgent: pendingAlert.urgent, title: pendingAlert.title)
        }
    }

    private func quotaColor(_ remaining: Double) -> NSColor {
        if remaining <= 10 { return .systemRed }
        if remaining <= 20 { return .systemOrange }
        let darkMode = NSApp.effectiveAppearance.bestMatch(from: [.darkAqua, .aqua]) == .darkAqua
        return darkMode
            ? NSColor(srgbRed: 0.34, green: 0.62, blue: 0.42, alpha: 1)
            : NSColor(srgbRed: 0.10, green: 0.43, blue: 0.25, alpha: 1)
    }

    private func row(_ text: String, in menu: NSMenu, color: NSColor = .labelColor, bold: Bool = false) {
        // Custom label views avoid macOS's disabled-menu-item grey, including at 0%.
        let entry = NSMenuItem()
        let view = NSView(frame: NSRect(x: 0, y: 0, width: 360, height: 26))
        let label = NSTextField(labelWithString: text)
        label.frame = NSRect(x: 18, y: 4, width: 324, height: 19)
        label.font = .systemFont(ofSize: 13, weight: bold ? .semibold : .regular)
        label.textColor = color
        label.lineBreakMode = .byTruncatingTail
        label.toolTip = text
        view.addSubview(label)
        entry.view = view
        menu.addItem(entry)
    }

    private func rebuild(_ menu: NSMenu) {
        menu.removeAllItems()
        row("Codex 帳戶餘額", in: menu, color: .systemBlue, bold: true)
        if let windows = usage?.windows {
            for w in windows {
                menu.addItem(.separator())
                row("\(w.label) · 剩餘 \(Int(w.remaining))%", in: menu, color: quotaColor(w.remaining), bold: true)
                let view = NSView(frame: NSRect(x: 0, y: 0, width: 360, height: 22))
                let track = NSView(frame: NSRect(x: 18, y: 7, width: 324, height: 8))
                track.wantsLayer = true
                track.layer?.backgroundColor = NSColor.labelColor.withAlphaComponent(0.15).cgColor
                track.layer?.cornerRadius = 4
                let fill = NSView(frame: NSRect(x: 0, y: 0, width: 324 * max(0, min(100, w.remaining)) / 100, height: 8))
                fill.wantsLayer = true
                fill.layer?.backgroundColor = quotaColor(w.remaining).cgColor
                fill.layer?.cornerRadius = 4
                track.addSubview(fill)
                view.addSubview(track)
                let bar = NSMenuItem()
                bar.view = view
                menu.addItem(bar)
                if let reset = w.reset {
                    let date = Date(timeIntervalSince1970: reset)
                    let f = DateFormatter()
                    f.locale = Locale(identifier: "zh_Hant_HK")
                    f.dateFormat = "M月d日 HH:mm z"
                    row("重設：\(f.string(from: date))", in: menu, color: .systemBlue)
                    let remaining = Int(date.timeIntervalSinceNow)
                    row(remaining > 0 ? "約 \(remaining / 3600) 小時 \((remaining % 3600) / 60) 分後" : "重設時間已到，等待伺服器更新", in: menu)
                }
            }
        }
        menu.addItem(.separator())
        if let error = error { row(error, in: menu, color: .systemOrange) }
        if let updated = usage?.updated {
            let f = DateFormatter()
            f.dateFormat = "HH:mm:ss"
            row("更新：\(f.string(from: Date(timeIntervalSince1970: updated))) · 每分鐘", in: menu)
        }
        row("只讀用量，不消耗對話 tokens", in: menu)
        menu.addItem(.separator())
        row("檢查規則", in: menu, color: .systemBlue, bold: true)
        row("每 60 秒讀取一次 Codex 額度（app-server，不做推理）", in: menu)
        row("5 小時視窗倒數：選單內每個視窗顯示距離重設的時間", in: menu)
        row("警報門檻：≤20% 橙色 · ≤10% 紅色（聲音＋彈窗）", in: menu)
        row("每個門檻只響一次；額度回升超過該門檻後才重新武裝", in: menu, bold: true)
        let test = NSMenuItem(title: "測試警報（不影響額度）", action: #selector(testAlert), keyEquivalent: "")
        test.target = self
        menu.addItem(test)
        let refreshItem = NSMenuItem(title: busy ? "更新中…" : "立即更新", action: #selector(refreshNow), keyEquivalent: "r")
        refreshItem.target = self
        refreshItem.isEnabled = !busy
        menu.addItem(refreshItem)
        let quit = NSMenuItem(title: "退出", action: #selector(quitApp), keyEquivalent: "q")
        quit.target = self
        menu.addItem(quit)
    }
    @objc func refreshNow() { refresh() }
    @objc func quitApp() { NSApp.terminate(nil) }

    private func checkAlerts() {
        var messages: [String] = []
        var resetMessages: [String] = []
        var urgent = false
        let f = DateFormatter()
        f.dateFormat = "M月d日 HH:mm z"
        for (index, w) in (usage?.windows ?? []).enumerated() {
            let outcome = alerts.consume(window: "\(w.minutes ?? -1):\(index)", remaining: w.remaining)
            let resetText = w.reset.map { f.string(from: Date(timeIntervalSince1970: $0)) } ?? "未知"
            if outcome.refilled {
                resetMessages.append("\(w.label)額度已重設，目前剩餘 \(Int(w.remaining))%\n下次重設：\(resetText)")
            }
            if let level = outcome.warning {
                urgent = urgent || level == 10
                messages.append("\(w.label)餘額剩返 \(Int(w.remaining))%（\(level)% 警報）\n重設：\(resetText)")
            }
        }
        if let data = try? JSONEncoder().encode(alerts) { UserDefaults.standard.set(data, forKey: "quotaAlerts") }
        let allMessages = messages + resetMessages
        if !allMessages.isEmpty {
            showAlert(allMessages.joined(separator: "\n\n"), urgent: urgent,
                      title: resetMessages.isEmpty ? nil : "Codex 額度已重設")
        }
    }

    private func showAlert(_ text: String, urgent: Bool, title: String? = nil) {
        guard !menuOpen else {
            pendingAlert = AlertPresentation(title: title ?? (urgent ? "Codex 額度偏低" : "Codex 額度提醒"),
                                             text: text, urgent: urgent)
            return
        }
        alertPopover?.close()
        guard let button = item.button else { return }
        let popover = NSPopover()
        popover.behavior = .applicationDefined
        popover.contentViewController = AlertPopoverViewController(
            title: title ?? (urgent ? "Codex 額度偏低" : "Codex 額度提醒"),
            message: text,
            urgent: urgent,
            dismissTarget: self,
            dismissAction: #selector(dismissAlert))
        alertPopover = popover
        popover.show(relativeTo: button.bounds, of: button, preferredEdge: .minY)
        NSSound(named: NSSound.Name(urgent ? "Basso" : "Glass"))?.play()
        updateTitle()
    }
    @objc func dismissAlert() {
        alertPopover?.close()
        alertPopover = nil
        updateTitle()
    }
    @objc func testAlert() { showAlert("呢個係測試提示，唔會改動你嘅額度或正式警報記錄。", urgent: false) }
}

let delegate = UsageMenu()
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
app.delegate = delegate
app.run()
