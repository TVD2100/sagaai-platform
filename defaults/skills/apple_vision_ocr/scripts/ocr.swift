// ocr.swift - recognise text in images with the macOS Vision framework.
//
// Usage: ocr <image> [<image> ...] [--languages ru-RU,en-US] [--accurate|--fast]
// Prints the recognised text to stdout in reading order: lines top to bottom,
// blocks of the same visual line left to right, one line per output line.
// Exits 0 on success, 2 on a usage error, 3 when an image cannot be read.

import Foundation
import ImageIO
import Vision

func fail(_ message: String, code: Int32) -> Never {
    FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
    exit(code)
}

var imagePaths: [String] = []
var languages: [String] = []
var accurate = true

var index = 1
let arguments = CommandLine.arguments
while index < arguments.count {
    let argument = arguments[index]
    switch argument {
    case "--languages":
        index += 1
        guard index < arguments.count else { fail("ocr: --languages needs a value", code: 2) }
        languages = arguments[index]
            .split(separator: ",")
            .map { $0.trimmingCharacters(in: .whitespaces) }
            .filter { !$0.isEmpty }
    case "--accurate":
        accurate = true
    case "--fast":
        accurate = false
    default:
        if argument.hasPrefix("--") {
            fail("ocr: unknown option \(argument)", code: 2)
        }
        imagePaths.append(argument)
    }
    index += 1
}

guard !imagePaths.isEmpty else {
    fail("ocr: no image given\nusage: ocr <image> [<image> ...] [--languages ru-RU,en-US] [--accurate|--fast]", code: 2)
}

/// Recognise one image and return its lines ordered for reading.
func recognise(path: String) throws -> [String] {
    let url = URL(fileURLWithPath: path)
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        throw NSError(domain: "ocr", code: 3,
                      userInfo: [NSLocalizedDescriptionKey: "cannot read image: \(path)"])
    }

    let request = VNRecognizeTextRequest()
    request.recognitionLevel = accurate ? .accurate : .fast
    request.usesLanguageCorrection = true
    if !languages.isEmpty {
        request.recognitionLanguages = languages
    }

    let handler = VNImageRequestHandler(cgImage: image, options: [:])
    try handler.perform([request])

    let observations = request.results ?? []
    // Vision reports blocks, not lines: group by the vertical centre and read
    // each group left to right so a two-column header does not swap around.
    let blocks = observations.compactMap { observation -> (CGFloat, CGFloat, String)? in
        guard let candidate = observation.topCandidates(1).first else { return nil }
        let box = observation.boundingBox
        let centreY = box.origin.y + box.size.height / 2
        let centreX = box.origin.x + box.size.width / 2
        return (centreY, centreX, candidate.string)
    }

    let tolerance: CGFloat = 0.012
    let sorted = blocks.sorted { $0.0 > $1.0 }
    var groups: [[(CGFloat, CGFloat, String)]] = []
    for block in sorted {
        if var last = groups.last, let anchor = last.first, abs(anchor.0 - block.0) <= tolerance {
            last.append(block)
            groups[groups.count - 1] = last
        } else {
            groups.append([block])
        }
    }

    return groups.flatMap { group in
        group.sorted { $0.1 < $1.1 }.map { $0.2 }
    }
}

var output: [String] = []
for path in imagePaths {
    do {
        output.append(contentsOf: try recognise(path: path))
    } catch {
        fail("ocr: \((error as NSError).localizedDescription)", code: 3)
    }
}

if output.isEmpty {
    // An image without text is a valid result, not a failure.
    exit(0)
}

print(output.joined(separator: "\n"))
