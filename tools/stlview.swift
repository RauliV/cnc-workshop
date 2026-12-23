import Foundation
import AppKit
// stlview in.stl out.png axis(x|y|z) size  -> orthographic depth render along +axis (looking from + side)
let a = CommandLine.arguments
let d = FileManager.default.contents(atPath: a[1])!
let axis = a[3]; let N = Int(a[4])!
let n = d.withUnsafeBytes { $0.load(fromByteOffset: 80, as: UInt32.self) }
var mn = [Float](repeating: 1e9, count: 3), mx = [Float](repeating: -1e9, count: 3)
func f(_ o: Int) -> Float { d.withUnsafeBytes { $0.loadUnaligned(fromByteOffset: o, as: Float.self) } }
var tris = [Float](); tris.reserveCapacity(Int(n) * 9)
for i in 0..<Int(n) { let b = 84 + i*50 + 12
  for k in 0..<9 { let v = f(b + k*4); tris.append(v); mn[k%3] = min(mn[k%3], v); mx[k%3] = max(mx[k%3], v) } }
print("triangles", n, "min", mn, "max", mx)
// projection: u,v axes and depth axis
let (iu, iv, iz): (Int, Int, Int) = axis == "x" ? (1, 2, 0) : axis == "y" ? (0, 2, 1) : (0, 1, 2)
let pad: Float = 3; for k in 0..<3 { mn[k] -= pad; mx[k] += pad }
let su = mx[iu]-mn[iu], sv = mx[iv]-mn[iv]; let s = Float(N-1) / max(su, sv)
let W = Int(su*s)+1, H = Int(sv*s)+1
var zb = [Float](repeating: -1e9, count: W*H)
var t = 0
while t < tris.count {
  var P = [(Float, Float, Float)]()
  for k in 0..<3 { let o = t + k*3; P.append(((tris[o+iu]-mn[iu])*s, (tris[o+iv]-mn[iv])*s, tris[o+iz])) }
  t += 9
  let x0 = max(0, Int(min(P[0].0, P[1].0, P[2].0))), x1 = min(W-1, Int(max(P[0].0, P[1].0, P[2].0))+1)
  let y0 = max(0, Int(min(P[0].1, P[1].1, P[2].1))), y1 = min(H-1, Int(max(P[0].1, P[1].1, P[2].1))+1)
  let den = (P[1].1-P[2].1)*(P[0].0-P[2].0) + (P[2].0-P[1].0)*(P[0].1-P[2].1)
  if abs(den) < 1e-12 { continue }
  if x0 > x1 || y0 > y1 { continue }
  for y in y0...y1 { for x in x0...x1 {
    let px = Float(x)+0.5, py = Float(y)+0.5
    let w0 = ((P[1].1-P[2].1)*(px-P[2].0) + (P[2].0-P[1].0)*(py-P[2].1)) / den
    let w1 = ((P[2].1-P[0].1)*(px-P[2].0) + (P[0].0-P[2].0)*(py-P[2].1)) / den
    let w2 = 1 - w0 - w1
    if w0 < 0 || w1 < 0 || w2 < 0 { continue }
    let z = w0*P[0].2 + w1*P[1].2 + w2*P[2].2
    let i = (H-1-y)*W + x
    if z > zb[i] { zb[i] = z } } }
}
// shaded image
var px = [UInt8](repeating: 30, count: W*H)
for y in 1..<H-1 { for x in 1..<W-1 { let i = y*W+x; if zb[i] < -1e8 { continue }
  var gx = zb[i+1]-zb[i-1], gy = zb[i-W]-zb[i+W]; if zb[i+1] < -1e8 || zb[i-1] < -1e8 { gx = 0 }; if zb[i-W] < -1e8 || zb[i+W] < -1e8 { gy = 0 }
  gx *= s/2; gy *= s/2
  let nl = sqrt(gx*gx+gy*gy+1); let sh = max(0, (-gx*(-0.5) + gy*(0.5) + 0.7)/nl/1.0)
  px[i] = UInt8(min(255, 40 + 215*sh)) } }
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H, bitsPerSample: 8, samplesPerPixel: 1, hasAlpha: false, isPlanar: false, colorSpaceName: .deviceWhite, bytesPerRow: W, bitsPerPixel: 8)!
px.withUnsafeBytes { memcpy(rep.bitmapData!, $0.baseAddress!, W*H) }
try rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[2]))
// raw depth for later
let raw = zb.map { $0 < -1e8 ? Float.nan : $0 }
FileManager.default.createFile(atPath: a[2] + ".f32", contents: raw.withUnsafeBufferPointer { Data(buffer: $0) })
print("image", W, H, "scale px/mm", s)
