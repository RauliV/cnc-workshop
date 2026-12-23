// Mini strap hardware for the statue goggles: tri-glide sliders for 3 mm and 2 mm straps and a strap junction.
import Foundation
let BAR = 1.2, SLOT_T = 1.3, T = 1.2, CLR = 0.6   // 3 perimeters with a 0.4 nozzle, CLR = strap width clearance
func box2(_ x: Double, _ y: Double, _ x0: Double, _ x1: Double, _ y0: Double, _ y1: Double) -> Double {
    max(max(x0 - x, x - x1), max(y0 - y, y - y1))
}
func extrude(_ d2: Double, _ z: Double, _ h: Double) -> Double { max(d2, max(-z, z - h)) }
// tri-glide: two slots side by side along the strap, centre bar between
func triglide(_ sw: Double) -> (Double, Double, Double) -> Double {
    let W = sw + CLR + 2*BAR, L = 2*SLOT_T + 3*BAR
    return { x, y, z in
        var d = box2(x, y, 0, L, -W/2, W/2)
        for i in 0..<2 {
            let x0 = BAR + Double(i)*(SLOT_T + BAR)
            d = max(d, -box2(x, y, x0, x0 + SLOT_T, -(sw + CLR)/2, (sw + CLR)/2))
        }
        return extrude(d, z, T)
    }
}
// junction: square plate, slot pair for the 3 mm strap along x and for the 2 mm strap along y
func junction(_ x: Double, _ y: Double, _ z: Double) -> Double {
    let A = 3.0 + CLR, B = 2.0 + CLR, P = A + 2*BAR + 2*SLOT_T + 2*BAR
    var d = box2(x, y, -P/2, P/2, -P/2, P/2)
    for sx in [-1.0, 1.0] {   // 3 mm strap passes along x: slots perpendicular to x
        let c = sx*(A/2 + BAR + SLOT_T/2)
        d = max(d, -box2(x, y, c - SLOT_T/2, c + SLOT_T/2, -A/2, A/2))
    }
    for sy in [-1.0, 1.0] {   // 2 mm strap along y
        let c = sy*(A/2 + BAR + SLOT_T/2)
        d = max(d, -box2(x, y, -B/2, B/2, c - SLOT_T/2, c + SLOT_T/2))
    }
    return extrude(d, z, T)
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


let H = 0.03
for (name, sw) in [("liukusolki_3mm_v2.stl", 3.0), ("liukusolki_2mm_v2.stl", 2.0)] {
    let W = sw + CLR + 2*BAR, L = 2*SLOT_T + 3*BAR
    writeSTL(name, mesh(triglide(sw), (-1, -W/2 - 1, -1), (L + 1, W/2 + 1, T + 1), H)); print(name)
}
writeSTL("risteyskappale_v2.stl", mesh(junction, (-7, -7, -1), (7, 7, T + 1), H)); print("risteyskappale_v2.stl")
