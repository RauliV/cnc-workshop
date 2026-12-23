// Full-size Lex relief on the larch board (138 x 96 design, board 140 x 98).
// Machine: X = design x (right), Y = 96 - design y (ears to the back). Rows along +X only (with the grain).
// G57: X0 Y0 = design front-left = board front-left + 1 mm, Z0 = board top (set after every tool change).
import Foundation
import AppKit

let hW = 1460, hH = 1040, hX0 = -4.0, hY0 = -4.0, hPX = 10.0
let hm: [Float] = FileManager.default.contents(atPath: "full_hmap2.f32")!.withUnsafeBytes { Array($0.bindMemory(to: Float.self)) }
let TOP = 5.0, BW = 138.0, BH = 96.0
@inline(__always) func h(_ xm: Double, _ ym: Double) -> Double {
    let c = min(hW-1, max(0, Int((xm - hX0)*hPX))), r = min(hH-1, max(0, Int((ym - hY0)*hPX)))
    return Double(hm[r*hW + c])
}
struct Tool { let name: String; let rmax: Double; let prof: (Double) -> Double }
let flat7 = Tool(name: "FLAT 7", rmax: 3.5) { _ in 0 }
let flat3 = Tool(name: "FLAT 3.175", rmax: 1.5875) { _ in 0 }
let ball3 = Tool(name: "BALL 3.175", rmax: 1.5875) { r in 1.5875 - sqrt(max(0, 1.5875*1.5875 - r*r)) }
let ball16 = Tool(name: "BALL 1.6 DREMEL 106", rmax: 0.8) { r in 0.8 - sqrt(max(0, 0.64 - r*r)) }
let vtan = tan(15.0 * Double.pi / 180)
let v30 = Tool(name: "V 30 DEG TIP 0.1", rmax: 0.05 + TOP*vtan + 0.1) { r in r <= 0.05 ? 0 : (r - 0.05)/vtan }
func tip(_ t: Tool, _ xm: Double, _ ym: Double) -> Double {
    var z = -10.0; let n = Int(ceil(t.rmax*hPX))
    for j in -n...n { for i in -n...n {
        let dx = Double(i)/hPX, dy = Double(j)/hPX, r = sqrt(dx*dx + dy*dy)
        if r > t.rmax { continue }
        let v = h(xm+dx, ym+dy) - t.prof(r); if v > z { z = v }
    } }
    return z
}
func fmt(_ v: Double) -> String { var s = String(format: "%.3f", v); while s.hasSuffix("0") { s.removeLast() }; if s.hasSuffix(".") { s.removeLast() }; return s == "-0" ? "0" : s }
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
let MAXLINES = 35000
func job(_ t: Tool, base: String, step: Double, ds: Double, feed: Int, stock: Double, levels: [Double]?, note: String) {
    // rows from the back (ears, design y = 0) to the front; each row along design x 0 -> 138
    var rows: [(Double, [Double])] = []
    var ym = 0.0
    while ym <= BH + 1e-9 {
        var zs: [Double] = []; var xm = 0.0
        while xm <= BW + 1e-9 { zs.append(tip(t, xm, ym) + stock - TOP); xm += ds }
        rows.append((ym, zs)); ym += step
    }
    var parts: [[String]] = [], cur: [String] = [], total = 0.0
    func flush() { if !cur.isEmpty { parts.append(cur); cur = [] } }
    for lev in levels ?? [-100] {
        for (ym, zs) in rows {
            let zc = zs.map { max($0, lev) }
            if zc.allSatisfy({ $0 >= -0.001 }) { continue }
            var seg = ["G0 X0 Y\(fmt(BH - ym))", "G0 Z1", "G1 Z\(fmt(zc[0])) F300", "F\(feed)"]
            var lastZ = zc[0], lastK = 0
            stamp(t, 0, ym, zc[0] + TOP)
            for (k, z) in zc.enumerated() where k > 0 {
                if abs(z - lastZ) > 0.005 || k == zc.count-1 {
                    // keep the end point of a constant run, otherwise the move would ramp across it
                    if k - 1 > lastK { seg.append("G1 X\(fmt(Double(k-1)*ds)) Z\(fmt(zc[k-1]))") }
                    // steep step (wall): never cut diagonally through it, stay at the higher level
                    let zp = zc[k-1]
                    if z < zp - 0.2 { seg.append("G1 X\(fmt(Double(k)*ds)) Z\(fmt(zp))") }
                    else if z > zp + 0.2 { seg.append("G1 X\(fmt(Double(k-1)*ds)) Z\(fmt(z))") }
                    seg.append("G1 X\(fmt(Double(k)*ds)) Z\(fmt(z))"); lastZ = z; lastK = k
                }
                stamp(t, Double(k)*ds, ym, z + TOP)
            }
            seg.append("G0 Z1")
            if cur.count + seg.count > MAXLINES { flush() }
            cur += seg; total += BW
        }
    }
    flush()
    for (pi, body) in parts.enumerated() {
        let G = ["(LEX V2 138 X 96, \(t.name), PART \(pi+1)/\(parts.count))", "(\(note))",
                 "(G57: X0 Y0 = DESIGN FRONT-LEFT, Z0 = BOARD TOP)",
                 "(SET Z AFTER EVERY TOOL CHANGE: G10 L20 P4 Z0)",
                 "(ROWS ALONG +X ONLY, RETURN IN THE AIR)",
                 "G21 G17 G90 G94 G57", "G0 Z5", "M3 S12000", "G4 P3"] + body + ["G0 Z5", "M5", "G0 X0 Y-15", "M30"]
        let name = parts.count == 1 ? "\(base).nc" : "\(base)_osa\(pi+1).nc"
        try! (G.joined(separator: "\n") + "\n").write(toFile: "levy_v2/" + name, atomically: true, encoding: .utf8)
        print(name, G.count, "lines")
    }
    print("  \(base): approx", Int(total/Double(feed)*1.15 + 1), "min cutting")
}
job(flat7, base: "lex1_rouhinta_tasa7", step: 4.0, ds: 0.5, feed: 900, stock: 0.6, levels: [-1, -2, -3, -4, -5], note: "ROUGHING, LEAVES 0.6 MM, STEPDOWN 1 MM")
job(flat3, base: "lex2_rouhinta_tasa3175", step: 1.2, ds: 0.5, feed: 800, stock: 0.3, levels: [-1, -2, -3, -4, -5], note: "REST ROUGHING, LEAVES 0.3 MM")
job(ball3, base: "lex3_pallo3175", step: 0.4, ds: 0.2, feed: 1000, stock: 0, levels: nil, note: "FINISH 1, STEPOVER 0.4")
job(ball16, base: "lex4_pallo16_dremel106", step: 0.15, ds: 0.1, feed: 700, stock: 0, levels: nil, note: "FINISH 2, STEPOVER 0.15")
job(v30, base: "lex5_v30", step: 0.1, ds: 0.1, feed: 900, stock: 0, levels: nil, note: "FINISH 3 DETAILS, STEPOVER 0.1")
// preview: target vs simulation over the design area
let rc0 = Int((0-hX0)*hPX), rr0 = Int((0-hY0)*hPX), RW = Int(BW*hPX), RH = Int(BH*hPX)
let OW = RW*2 + 30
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
shade({ x, y in Double(hm[(y+rr0)*hW + x+rc0]) }, 0)
shade({ x, y in sim[(y+rr0)*hW + x+rc0] }, RW + 30)
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: OW, pixelsHigh: RH, bitsPerSample: 8, samplesPerPixel: 3, hasAlpha: false, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: OW*3, bitsPerPixel: 24)!
px.withUnsafeBytes { memcpy(rep.bitmapData!, $0.baseAddress!, OW*RH*3) }
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "levy_v2/lex_v2_tavoite_vs_simulaatio.png"))
