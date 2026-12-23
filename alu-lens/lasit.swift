// Rex Specs style goggles for the Lex statue, parametric. Two STLs: frame (TPU) and lens (alu / print).
// Coordinates: x across the face (left-right), y up, z forward (away from the face). Units mm.
// The lens is a cylindrical shield wrapped around the face (axis = y), one piece over both eyes,
// with a nose notch at the bottom centre. The frame is a rim around the lens edge with a groove
// that holds the lens, and a strap lug on each side.
import Foundation

let S = Double(CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "1") ?? 1   // scale
let LW = 30.0*S, LH = 12.0*S          // lens chord width and height
let RC = 20.0*S                       // wrap radius around the face (lens, final shape)
let RCF = (CommandLine.arguments.count > 2 ? Double(CommandLine.arguments[2]) ?? 20 : 20)*S   // frame radius; default = lens radius (print standing upright, no supports)
let LT = 0.8*S                        // lens thickness
let NW = 9.0*S, ND = 4.5*S            // nose notch width and depth (from the bottom edge)
let RIM = 1.6*S, FT = 2.2*S           // frame rim width (outside the lens edge) and frame thickness
let GROOVE = 0.6*S                    // (old, not used for the groove any more)
let CLEAR = 0.05*S                    // recess goes this far past the lens edge (TPU prints holes ~0.1 small -> snug) (was -0.6: the edge zone was solid, frame too tight)
let LTG = (CommandLine.arguments.count > 3 ? Double(CommandLine.arguments[3]) ?? 0.8 : 0.8)*S   // real lens thickness for the groove
let LUGW = 3.0*S, LUGH = 5.0*S, SLOT = 1.2*S   // strap lugs

let halfAng = asin(min(1, (LW/2)/RC))
// lens outline in (s, y), s = arc length from the centre
let SW = RC*halfAng
func outline(_ s: Double, _ y: Double) -> Double {          // 2D signed distance, rounded rect with nose notch
    let r = 4.0*S
    let qx = abs(s) - (SW - r), qy = abs(y) - (LH/2 - r)
    let rr = sqrt(pow(max(qx, 0), 2) + pow(max(qy, 0), 2)) + min(max(qx, qy), 0) - r
    // nose notch: capsule from below the lens up to height -LH/2 + ND, radius NW/2
    let top = -LH/2 + ND - NW/2, bot = -LH/2 - 10*S
    let cy = min(max(y, bot), top)
    let n = sqrt(s*s + (y - cy)*(y - cy)) - NW/2
    return max(rr, -n)
}
// cylinder coordinates: face centre at z = -RC, the shield bulges toward +z
func cylR(_ x: Double, _ y: Double, _ z: Double, _ R: Double) -> (Double, Double, Double) {
    let dx = x, dz = z + R
    let r = sqrt(dx*dx + dz*dz), a = atan2(dx, dz)
    return (r - R + RC, a*R, y)             // radius mapped to the lens radius, arc length, height
}
func cyl(_ x: Double, _ y: Double, _ z: Double) -> (Double, Double, Double) { cylR(x, y, z, RC) }
func lens(_ x: Double, _ y: Double, _ z: Double) -> Double {
    let (r, s, h) = cyl(x, y, z)
    let shell = abs(r - RC) - LT/2
    return max(shell, outline(s, h))
}
func frame(_ x: Double, _ y: Double, _ z: Double) -> Double {
    let (r, s, h) = cylR(x, y, z, RCF)      // same arc lengths as the lens, flatter bend
    let o = outline(s, h)
    let band = max(abs(r - (RC - FT/2 + LT/2)) - FT/2, max(o - RIM, -(o + GROOVE + 1.2*S)))   // rim ring around the edge
    let slotCut = max(abs(r - RC) - LTG/2 - 0.05*S, o - CLEAR)                               // groove for the lens, open to the inside
    var d = max(band, -slotCut)
    for side in [-1.0, 1.0] {                                                                // strap lugs
        let ls = side*(SW + RIM + LUGW/2), dsx = abs(s - ls) - LUGW/2, dsy = abs(h) - LUGH/2
        let lug = max(max(dsx, dsy), abs(r - (RC - FT/2 + LT/2)) - FT/2)
        let slot = max(max(abs(s - ls) - SLOT/2, abs(h) - (LUGH/2 - 1.0*S)), abs(r - (RC - FT/2 + LT/2)) - FT)
        d = min(d, max(lug, -slot))
    }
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
let H = 0.08*S
let box = (-(LW/2 + RIM + LUGW + 2*S), -(LH/2 + RIM + 2*S), -RC - 1*S)   // deep enough for the lugs that wrap further back
let boxHi = (LW/2 + RIM + LUGW + 2*S, LH/2 + RIM + 2*S, FT + 2*S)
writeSTL("lasit_kehys_TPU.stl", mesh(frame, box, boxHi, H)); print("frame ok")
writeSTL("lasit_linssi.stl", mesh(lens, box, boxHi, H)); print("lens ok")
