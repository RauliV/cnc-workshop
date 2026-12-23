import AppKit
let a = CommandLine.arguments   // in, out.raw, W, H, cropY0(px from top)
let img = NSImage(contentsOfFile: a[1])!; let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil)!
let W = Int(a[3])!, H = Int(a[4])!, y0 = Double(a[5])!
let src = cg.cropping(to: CGRect(x: 0, y: y0, width: Double(cg.width), height: Double(cg.height)-y0))!
var buf = [UInt8](repeating: 255, count: W*H)
let ctx = CGContext(data: &buf, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: 0)!
ctx.interpolationQuality = .high
ctx.draw(src, in: CGRect(x: 0, y: 0, width: W, height: H))
FileManager.default.createFile(atPath: a[2], contents: Data(buf))
