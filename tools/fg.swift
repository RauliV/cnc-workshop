import Vision
import AppKit
import CoreImage
let url = URL(fileURLWithPath: CommandLine.arguments[1])
let req = VNGenerateForegroundInstanceMaskRequest()
let h = VNImageRequestHandler(url: url)
try h.perform([req])
guard let r = req.results?.first else { print("no result"); exit(1) }
print("instances:", r.allInstances.count)
let buf = try r.generateScaledMaskForImage(forInstances: r.allInstances, from: h)
let ci = CIImage(cvPixelBuffer: buf)
let ctx = CIContext()
let cg = ctx.createCGImage(ci, from: ci.extent)!
let rep = NSBitmapImageRep(cgImage: cg)
try rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[2]))
print(cg.width, cg.height)
