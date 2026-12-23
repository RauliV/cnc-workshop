// Magnetic mini buckle for the statue chin strap. Magnet D3.5 x 1.85 in the female part,
// thin steel disc (or a second magnet) in the tongue. x = along the strap, y = across, z = up.
import Foundation
let S = 1.0
let MD = 3.8, MT = 2.0            // magnet pocket (magnet 3.5 x 1.85)
let SD = 3.8, ST = 0.6            // tongue pocket for a steel disc / washer (or deepen for a 2nd magnet)
let STRAP_W = 2.6, STRAP_T = 1.3  // strap slot (2 mm strap)
let WALL = 1.2                    // bars and rails, 3 perimeters with a 0.4 nozzle
let FW = 8.4, FL = 10.2, FH = 2.8 // female plate
let RAIL = WALL, RAILH = 1.2      // side rails that guide the tongue
let TW = FW - 2*RAIL - 0.4, TL = 6.5, TH = 1.2   // tongue
func box(_ x: Double, _ y: Double, _ z: Double, _ x0: Double, _ x1: Double, _ y0: Double, _ y1: Double, _ z0: Double, _ z1: Double) -> Double {
    let qx = max(x0 - x, x - x1), qy = max(y0 - y, y - y1), qz = max(z0 - z, z - z1)
    return max(qx, max(qy, qz))
}
func cylZ(_ x: Double, _ y: Double, _ z: Double, _ cx: Double, _ r: Double, _ z0: Double, _ z1: Double) -> Double {
    max(sqrt((x-cx)*(x-cx) + y*y) - r, max(z0 - z, z - z1))
}
// Female: strap slot at the x = 0 end, a stop wall just inside it, tongue enters from the open x = FL end.
let STOP0 = WALL + STRAP_T, STOP1 = STOP0 + WALL  // stop wall (tongue tip rests against x = STOP1)
let MX = (STOP1 + FL) / 2                          // magnet centre in the female part
func female(_ x: Double, _ y: Double, _ z: Double) -> Double {
    var d = box(x, y, z, 0, FL, -FW/2, FW/2, 0, FH)
    d = min(d, box(x, y, z, 0, FL, -FW/2, -FW/2 + RAIL, FH, FH + RAILH))      // rails
    d = min(d, box(x, y, z, 0, FL, FW/2 - RAIL, FW/2, FH, FH + RAILH))
    d = min(d, box(x, y, z, STOP0, STOP1, -FW/2, FW/2, FH, FH + RAILH))       // stop wall
    d = max(d, -cylZ(x, y, z, MX, MD/2, FH - MT, FH + 1))                    // magnet pocket open on top
    d = max(d, -box(x, y, z, WALL, WALL + STRAP_T, -STRAP_W/2, STRAP_W/2, -1, FH + RAILH + 1))   // strap slot
    return d
}
// Tongue: tip at u = 0 (rests on the stop), strap slot near the tail, so the straps leave in opposite directions.
let TLEN = TL + 0.6 + STRAP_T + WALL
let UM = MX - STOP1                                // pocket centre from the tip, lines up with the magnet
func tongue(_ x: Double, _ y: Double, _ z: Double) -> Double {
    var d = box(x, y, z, 0, TLEN, -TW/2, TW/2, 0, TH)
    d = max(d, -cylZ(x, y, z, UM, SD/2, -1, ST))                             // disc pocket open underneath
    d = max(d, -box(x, y, z, TLEN - WALL - STRAP_T, TLEN - WALL, -STRAP_W/2, STRAP_W/2, -1, TH + 1))   // strap slot
    return d
}

// surface nets mesher (same as the knife handle)
func mesh(_ f: (Double, Double, Double) -> Double, _ lo: (Double, Double, Double), _ hi: (Double, Double, Double), _ h: Double) -> [[Float]] {
    let nx = Int((hi.0-lo.0)/h)+1, ny = Int((hi.1-lo.1)/h)+1, nz = Int((hi.2-lo.2)/h)+1
    var v = [Double](repeating: 0, count: nx*ny*nz)
    func id(_ i: Int, _ j: Int, _ k: Int) -> Int { (k*ny + j)*nx + i }
    for k in 0..<nz { for j in 0..<ny { for i in 0..<nx { v[id(i,j,k)] = f(lo.0+Double(i)*h, lo.1+Double(j)*h, lo.2+Double(k)*h) } } }
    var vert = [Int: (Double, Double, Double)]()
    let corners = [(0,0,0),(1,0,0),(0,1,0),(1,1,0),(0,0,1),(1,0,1),(0,1,1),(1,1,1)]
    let edges = [(0,1),(2,3),(4,5),(6,7),(0,2),(1,3),(4,6),(5,7),(0,4),(1,5),(2,6),(3,7)]
    for k in 0..<nz-1 { for j in 0..<ny-1 { for i in 0..<nx-1 {
        var s = [Double](); for c in corners { s.append(v[id(i+c.0, j+c.1, k+c.2)]) }
        let ins = s.filter { $0 < 0 }.count; if ins == 0 || ins == 8 { continue }
        var px = 0.0, py = 0.0, pz = 0.0, n = 0.0
        for (a, b) in edges where (s[a] < 0) != (s[b] < 0) {
            let t = s[a]/(s[a]-s[b]); let ca = corners[a], cb = corners[b]
            px += Double(ca.0)+t*Double(cb.0-ca.0); py += Double(ca.1)+t*Double(cb.1-ca.1); pz += Double(ca.2)+t*Double(cb.2-ca.2); n += 1
        }
        vert[id(i,j,k)] = (lo.0+(Double(i)+px/n)*h, lo.1+(Double(j)+py/n)*h, lo.2+(Double(k)+pz/n)*h)
    } } }
    var tris = [[Float]]()
    func quad(_ a: Int, _ b: Int, _ c: Int, _ d: Int, _ flip: Bool) {
        guard let A = vert[a], let B = vert[b], let C = vert[c], let D = vert[d] else { return }
        let q = flip ? [A, D, C, B] : [A, B, C, D]
        for t in [[q[0], q[1], q[2]], [q[0], q[2], q[3]]] { tris.append(t.flatMap { [Float($0.0), Float($0.1), Float($0.2)] }) }
    }
    for k in 1..<nz-1 { for j in 1..<ny-1 { for i in 1..<nx-1 {
        let s0 = v[id(i,j,k)] < 0
        if s0 != (v[id(i+1,j,k)] < 0) { quad(id(i,j-1,k-1), id(i,j,k-1), id(i,j,k), id(i,j-1,k), !s0) }
        if s0 != (v[id(i,j+1,k)] < 0) { quad(id(i-1,j,k-1), id(i-1,j,k), id(i,j,k), id(i,j,k-1), !s0) }
        if s0 != (v[id(i,j,k+1)] < 0) { quad(id(i-1,j-1,k), id(i,j-1,k), id(i,j,k), id(i-1,j,k), !s0) }
    } } }
    return tris
}
func writeSTL(_ path: String, _ tris: [[Float]]) {
    var d = Data(count: 80); var n = UInt32(tris.count); d.append(Data(bytes: &n, count: 4))
    for t in tris {
        let u = (t[3]-t[0], t[4]-t[1], t[5]-t[2]), w = (t[6]-t[0], t[7]-t[1], t[8]-t[2])
        var nn = [u.1*w.2-u.2*w.1, u.2*w.0-u.0*w.2, u.0*w.1-u.1*w.0]; let l = sqrt(nn[0]*nn[0]+nn[1]*nn[1]+nn[2]*nn[2]); if l > 0 { nn = nn.map { $0/l } }
        var rec = nn + t; d.append(Data(bytes: &rec, count: 48)); var z: UInt16 = 0; d.append(Data(bytes: &z, count: 2))
    }
    try! d.write(to: URL(fileURLWithPath: path))
}

let H = 0.04
writeSTL("lukko_naaras_v2.stl", mesh(female, (-1, -FW/2 - 1, -1), (FL + 1, FW/2 + 1, FH + RAILH + 1), H)); print("female ok")
writeSTL("lukko_kieli_v2.stl", mesh(tongue, (-1, -TW/2 - 1, -1), (TLEN + 1, TW/2 + 1, TH + 1), H)); print("tongue ok")
// variant: second magnet in the tongue (pocket 2.0 deep, 0.6 floor on top)
func tongue2(_ x: Double, _ y: Double, _ z: Double) -> Double {
    var d = box(x, y, z, 0, TLEN, -TW/2, TW/2, 0, MT + 0.6)
    d = max(d, -cylZ(x, y, z, UM, MD/2, -1, MT))
    d = max(d, -box(x, y, z, TLEN - WALL - STRAP_T, TLEN - WALL, -STRAP_W/2, STRAP_W/2, -1, MT + 1.6))
    return d
}
writeSTL("lukko_kieli_2magneettia_v2.stl", mesh(tongue2, (-1, -TW/2 - 1, -1), (TLEN + 1, TW/2 + 1, MT + 1.6), H)); print("tongue2 ok")
