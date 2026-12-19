// Optional local helper. Read a re-encoded crop from stdin, never the original path.
import Foundation
import Vision

let bytes = FileHandle.standardInput.readDataToEndOfFile()
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = false
request.recognitionLanguages = ["en-US"]
request.minimumTextHeight = 0.012
do {
    try VNImageRequestHandler(data: bytes, options: [:]).perform([request])
    for line in (request.results ?? []).prefix(16) {
        if let word = line.topCandidates(1).first, word.confidence >= 0.75 {
            print(word.string)
        }
    }
} catch {
    exit(1)
}
