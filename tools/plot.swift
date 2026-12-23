import AppKit
let a = CommandLine.arguments
let text = try! String(contentsOfFile: a[1])
let W = 520, H = 720, sc: CGFloat = 2.2, ox: CGFloat = -20*2.2+20, oy: CGFloat = -20*2.2+20
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
NSColor.white.setFill(); NSRect(x: 0, y: 0, width: W, height: H).fill()
NSColor(white: 0.85, alpha: 1).setStroke(); NSBezierPath(rect: NSRect(x: ox+20*sc, y: oy+20*sc, width: 210*sc, height: 297*sc)).stroke()
var x: CGFloat = 0, y: CGFloat = 0, on = false
let p = NSBezierPath(); p.lineWidth = 1.2; NSColor.red.setStroke()
for line in text.split(separator: "\n") {
  let l = String(line)
  if l.hasPrefix("M4") { on = true; continue }; if l.hasPrefix("M5") { on = false; continue }
  guard l.hasPrefix("G0") || l.hasPrefix("G1") else { continue }
  var nx = x, ny = y
  for part in l.split(separator: " ") { if part.hasPrefix("X") { nx = CGFloat(Double(part.dropFirst())!) }; if part.hasPrefix("Y") { ny = CGFloat(Double(part.dropFirst())!) } }
  if on && l.hasPrefix("G1") { p.move(to: NSPoint(x: ox+x*sc, y: oy+y*sc)); p.line(to: NSPoint(x: ox+nx*sc, y: oy+ny*sc)) }
  x = nx; y = ny
}
p.stroke()
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[2]))
