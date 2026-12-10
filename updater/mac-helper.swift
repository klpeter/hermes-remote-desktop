import AppKit
import Foundation
let args = CommandLine.arguments
if args.count == 2 && args[1] == "running" {
    let running = NSWorkspace.shared.runningApplications.contains {
        $0.bundleIdentifier == "com.nousresearch.hermes-light-eed4243" ||
        $0.bundleURL?.path == "/Applications/Hermes.app"
    }
    print(running ? "yes" : "no")
} else if args.count == 4 && args[1] == "icon" {
    guard let image = NSImage(contentsOfFile: args[2]),
          NSWorkspace.shared.setIcon(image, forFile: args[3], options: []) else {
        fputs("Could not set custom icon\n", stderr)
        exit(1)
    }
} else { exit(2) }
