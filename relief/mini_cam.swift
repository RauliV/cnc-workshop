// Test-piece CAM for the Lex relief: 4 tools, unidirectional raster, plus a material-removal simulation.
// Region (board mm): x 78..123, y 15..45 (y from the board top edge). Rotated 90 deg onto the pine beam:
//   machine X = y - 15   (motif "up" -> -X),   machine Y = x - 78   (motif "right" -> +Y, rows along the grain)
import Foundation
import AppKit

let hW = 730, hH = 520, hX0 = -2.0, hY0 = -2.0, hPX = 10.0    // half scale: 1 px = 0.1 test mm
let raw = FileManager.default.contents(atPath: "mini_hmap.f32")!
let hm: [Float] = raw.withUnsafeBytes { Array($0.bindMemory(to: Float.self)) }
let TOP = 2.0
func h(_ xm: Double, _ ym: Double) -> Double {
    let c = min(hW-1, max(0, Int((xm - hX0)*hPX))), r = min(hH-1, max(0, Int((ym - hY0)*hPX)))
    return 0.5*Double(hm[r*hW + c])
}
struct Tool { let name: String; let rmax: Double; let prof: (Double) -> Double }   // prof(r): tool surface above tip
let flat3 = Tool(name: "FLAT 3.175", rmax: 1.5875) { _ in 0 }
let ball3 = Tool(name: "BALL 3.175", rmax: 1.5875) { r in 1.5875 - sqrt(max(0, 1.5875*1.5875 - r*r)) }
let ball16 = Tool(name: "BALL 1.6 (DREMEL 106)", rmax: 0.8) { r in 0.8 - sqrt(max(0, 0.64 - r*r)) }
let vtan = tan(15.0 * Double.pi / 180)
let v30 = Tool(name: "V 30 DEG, TIP 0.1", rmax: 0.05 + TOP*vtan + 0.1) { r in r <= 0.05 ? 0 : (r - 0.05)/vtan }
// drop cutter: lowest tip height (mm above background) that does not gouge the model
func tip(_ t: Tool, _ xm: Double, _ ym: Double) -> Double {
    var z = -10.0; let n = Int(ceil(t.rmax*hPX))
    for j in -n...n { for i in -n...n {
        let dx = Double(i)/hPX, dy = Double(j)/hPX, r = sqrt(dx*dx + dy*dy)
        if r > t.rmax { continue }
        z = max(z, h(xm+dx, ym+dy) - t.prof(r))
    } }
    return z
}
let RX0 = 0.0, RX1 = 69.0, RY0 = 0.0, RY1 = 48.0
func fmt(_ v: Double) -> String { var s = String(format: "%.3f", v); while s.hasSuffix("0") { s.removeLast() }; if s.hasSuffix(".") { s.removeLast() }; return s == "-0" ? "0" : s }
// simulation grid (material top, mm above background)
var sim = [Double](repeating: TOP, count: hW*hH)
func stamp(_ t: Tool, _ xm: Double, _ ym: Double, _ zt: Double) {
    let n = Int(ceil(t.rmax*hPX)); let c0 = Int((xm-hX0)*hPX), r0 = Int((ym-hY0)*hPX)
    for j in -n...n { for i in -n...n {
        let c = c0+i, r = r0+j; if c < 0 || r < 0 || c >= hW || r >= hH { continue }
        let dx = (Double(c)+0.5)/hPX + hX0 - xm, dy = (Double(r)+0.5)/hPX + hY0 - ym, rr = sqrt(dx*dx+dy*dy)
        if rr > t.rmax { continue }
        let zz = zt + t.prof(rr); if zz < sim[r*hW+c] { sim[r*hW+c] = zz }
    } }
}
func job(_ t: Tool, file: String, step: Double, ds: Double, feed: Int, stock: Double, levels: [Double]?, note: String) {
    var G = ["(LEX RELIEF MINI 69 X 48 MM (HALF SCALE), \(t.name))", "(\(note))",
             "(G56: X0 Y0 = FRONT-LEFT, AREA X0-48 Y0-69, Z0 = TOP)",
             "(SET Z AFTER EVERY TOOL CHANGE: G10 L20 P3 Z0)",
             "(ROWS ALONG +Y ONLY, RETURN IN THE AIR: NO BACKLASH)",
             "G21 G17 G90 G94 G56", "G0 Z5", "M3 S12000", "G4 P3"]
    var len = 0.0, prev: [Double]? = nil
    var ym = RY0
    var rows: [(Double, [Double])] = []
    while ym <= RY1 + 1e-9 {
        var zs: [Double] = []; var xm = RX0
        while xm <= RX1 + 1e-9 { zs.append(tip(t, xm, ym) + stock - TOP); xm += ds }
        rows.append((ym, zs)); ym += step
    }
    for lev in levels ?? [-100] {
        for (ym, zs) in rows {
            let zc = zs.map { max($0, lev) }
            if let p = prev, zip(zc, zs).allSatisfy({ $0.0 >= p.max()! }) && levels != nil && lev != levels!.first { }
            if zc.allSatisfy({ $0 >= 0 }) { continue }                    // nothing to cut on this row
            let X = ym
            G.append("G0 X\(fmt(X)) Y0"); G.append("G0 Z1")
            G.append("G1 Z\(fmt(zc[0])) F300"); G.append("F\(feed)")
            var lastZ = zc[0], lastK = 0
            for (k, z) in zc.enumerated() where k > 0 {
                let Y = Double(k)*ds
                if abs(z - lastZ) > 0.005 || k == zc.count-1 {
                    if k - 1 > lastK { G.append("G1 Y\(fmt(Double(k-1)*ds)) Z\(fmt(zc[k-1]))") }
                    G.append("G1 Y\(fmt(Y)) Z\(fmt(z))"); lastZ = z; lastK = k
                }
                stamp(t, RX0 + Y, ym, z + TOP)
            }
            stamp(t, RX0, ym, zc[0] + TOP)
            G.append("G0 Z1")
            len += (RX1 - RX0)
        }
        prev = nil
    }
    G += ["G0 Z5", "M5", "G0 X0 Y-10", "M30"]
    try! (G.joined(separator: "\n") + "\n").write(toFile: "mini/" + file, atomically: true, encoding: .utf8)
    print(file, G.count, "lines, approx", Int(len/Double(feed)*1.15 + 1), "min cutting")
}
job(flat3, file: "mini1_rouhinta_tasa3175.nc", step: 1.2, ds: 0.5, feed: 800, stock: 0.3, levels: [-1, -2], note: "ROUGHING, LEAVES 0.3 MM, STEPDOWN 1 MM")
job(ball3, file: "mini2_pallo3175.nc", step: 0.4, ds: 0.2, feed: 1000, stock: 0, levels: nil, note: "FINISH 1, STEPOVER 0.4")
job(ball16, file: "mini3_pallo16_dremel106.nc", step: 0.15, ds: 0.1, feed: 700, stock: 0, levels: nil, note: "FINISH 2, STEPOVER 0.15")
job(v30, file: "mini4_v30.nc", step: 0.1, ds: 0.1, feed: 900, stock: 0, levels: nil, note: "FINISH 3 DETAILS, STEPOVER 0.1")
// render target and simulated result side by side (region only), light from top-left in motif orientation
let rc0 = Int((RX0-hX0)*hPX), rr0 = Int((RY0-hY0)*hPX), RW = Int((RX1-RX0)*hPX), RH = Int((RY1-RY0)*hPX)
let OW = RW*2 + 20
var px = [UInt8](repeating: 255, count: OW*RH*3)
func shade(_ g: (Int, Int) -> Double, _ ox: Int) {
    for y in 1..<RH-1 { for x in 1..<RW-1 {
        let gx = (g(x+1, y) - g(x-1, y)) * hPX/2, gy = (g(x, y+1) - g(x, y-1)) * hPX/2
        let n = sqrt(gx*gx + gy*gy + 1); let s = max(0, (0.6*gx + 0.6*gy + 0.53)/n)
        let v = (0.3 + 0.7*s) * (0.6 + 0.4*g(x, y)/TOP)
        let i = (y*OW + x + ox)*3
        px[i] = UInt8(min(255, 240*v)); px[i+1] = UInt8(min(255, 205*v)); px[i+2] = UInt8(min(255, 155*v))
    } }
}
shade({ x, y in 0.5*Double(hm[(y+rr0)*hW + x+rc0]) }, 0)
shade({ x, y in sim[(y+rr0)*hW + x+rc0] }, RW + 20)
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: OW, pixelsHigh: RH, bitsPerSample: 8, samplesPerPixel: 3, hasAlpha: false, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: OW*3, bitsPerPixel: 24)!
px.withUnsafeBytes { memcpy(rep.bitmapData!, $0.baseAddress!, OW*RH*3) }
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "mini/mini_tavoite_vs_simulaatio.png"))
