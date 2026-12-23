#!/usr/bin/env -S ${HOME}/.venv/cad/bin/python
# Kytkinvarsi v1 (10.11.2026): kytkinproben ensimmäinen toimintakoe. Ø3,175-varsi karan holkkiin ja päässä
# upotus 3×4×2-tact-kytkimelle painike alaspäin. Johdot: juotostila kytkimen yläpuolella päädyissä ja
# säteittäiset tunnelit kyljen läpi ulos (ei holkin mutterin alle). Kokeessa kytkimen painike koskettaa suoraan pintaa (ei vielä kärkeä).
#   ~/.venv/cad/bin/python kytkinvarsi_v1.py [--varsi tulostettu|teras] [--sw 4.0 3.0 2.0] [--nappi 0.5]
# -> kytkinvarsi_v1_<varsi>.stl, kytkinvarsi_v1.png. Mitat mm, z ylöspäin, z = 0 pään alapinta.
# Tulostus pää alaspäin (alapinta alustalla, tasku avautuu alustaan päin: ei tukia).
import argparse, math, struct
import numpy as np
from manifold3d import Manifold, set_circular_segments

set_circular_segments(96)
ap = argparse.ArgumentParser()
ap.add_argument("--varsi", choices=["tulostettu", "teras"], default="teras",
                help="tulostettu = Ø3,175-varsi samaa kappaletta; teras = reikä teräksiselle Ø3,175-tapille")
ap.add_argument("--sw", type=float, nargs=3, default=[4.0, 3.0, 2.0], help="kytkin X Y korkeus (painike mukana)")
ap.add_argument("--nappi", type=float, default=0.5, help="painikkeen ulkonema rungosta")
ap.add_argument("--ulkonema", type=float, default=0.3, help="painike pään alapinnan alapuolella")
ap.add_argument("--valys", type=float, default=0.1, help="taskun välys / sivu")
ap.add_argument("--johto", type=float, default=1.2, help="johtokanavan leveys ja syvyys")
ap.add_argument("--juotos", type=float, default=1.2, help="juotostila kytkimen päädyissä (X)")
ap.add_argument("--jalka", type=float, default=0.6, help="juotostila alkaa näin paljon taskun pohjan alapuolelta")
ap.add_argument("--juotos-yla", type=float, default=0.8, help="juotostila taskun pohjan yläpuolella")
ap.add_argument("--d-paa", type=float, default=10.0); ap.add_argument("--h-paa", type=float, default=10.0)
ap.add_argument("--d-varsi", type=float, default=3.175); ap.add_argument("--l-varsi", type=float, default=16.0)
ap.add_argument("--reika", type=float, default=3.20, help="teräksisen tapin reikä (tulostetaan, kalvitaan)")
ap.add_argument("--reika-syv", type=float, default=6.0)
a = ap.parse_args()

sx, sy, sh = a.sw
body = sh - a.nappi                       # kytkimen runko ilman painiketta
pocket_d = sh - a.ulkonema
R = a.d_paa / 2
HP = a.h_paa

def cube(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

head = Manifold.cylinder(HP, R)
ch = 0.5                                  # alareunan viiste
cut = Manifold.cylinder(ch, R + 2) - Manifold.cylinder(ch, R - ch, R)
head = head - cut
part = head
if a.varsi == "tulostettu":
    part = part + Manifold.cylinder(a.l_varsi, a.d_varsi / 2).translate([0, 0, HP])
    # pieni viiste varren juureen ei tarpeen holkin takia; varren pää viisteellä
else:
    part = part - Manifold.cylinder(a.reika_syv + 0.01, a.reika / 2).translate([0, 0, HP - a.reika_syv])
    part = part - Manifold.cylinder(0.4, a.reika / 2 + 0.4, a.reika / 2).translate([0, 0, HP - 0.4 + 0.001])

v = a.valys
# kytkintasku (X = kytkimen pitkä sivu)
part = part - cube(-sx / 2 - v, -sy / 2 - v, -0.01, sx / 2 + v, sy / 2 + v, pocket_d)
# juotostila kytkimen yläpuolella (jalat lähtevät rungon pohjasta päädyistä, pohja ylöspäin taskussa):
# tasku on tarkka X:ssä alhaalta, ja vasta jalkojen tasolta (pocket_d - jalka) leveämpi päädyistä.
js, jt = a.juotos, a.jalka
for s_ in (-1, 1):                         # keskiosa (X ±(sx/2 - 0,6)) jää taskun pohjaksi: kytkin nojaa siihen
    x_in, x_out = s_ * (sx / 2 - 0.6), s_ * (sx / 2 + v + js)
    part = part - cube(min(x_in, x_out), -sy / 2 - v, pocket_d - jt, max(x_in, x_out), sy / 2 + v, pocket_d + a.juotos_yla)
# johdot: säteittäiset tunnelit juotostilasta kyljen läpi ulos (johdot lähtevät sivulle, eivät holkin mutterille)
w = a.johto
zt0, zt1 = pocket_d - jt, pocket_d - jt + w
for s_ in (-1, 1):
    part = part - cube(min(s_ * (sx / 2 + v), s_ * (R + 1)), -w / 2, zt0, max(s_ * (sx / 2 + v), s_ * (R + 1)), w / 2, zt1)
# suuntamerkki: tasainen viiste +Y-kylkeen (kytkimen lyhyt sivu ± X, johdot ±X)
part = part - cube(-R, R - 0.4, 2.0, R, R + 1, HP + 0.01)

mesh = part.to_mesh()
V = np.asarray(mesh.vert_properties)[:, :3]
T = np.asarray(mesh.tri_verts)
out = f"kytkinvarsi_v1_{a.varsi}.stl"
with open(out, "wb") as f:
    f.write(b"kytkinvarsi_v1".ljust(80, b" ")); f.write(struct.pack("<I", len(T)))
    for t in T:
        p = V[t]; n = np.cross(p[1] - p[0], p[2] - p[0]); L = np.linalg.norm(n)
        n = n / L if L > 0 else n
        f.write(struct.pack("<12fH", *n, *p[0], *p[1], *p[2], 0))
bb = part.bounding_box()
print(f"{out}: {len(T)} kolmiota, tilavuus {part.volume():.0f} mm³, laatikko {np.round(bb, 2).tolist()}, genus {part.genus()}")
print(f"tasku {sx + 2 * v:.2f} × {sy + 2 * v:.2f} × {pocket_d:.2f}, painike ulkona {a.ulkonema}, juotostila {js} päädyissä z {pocket_d - jt:.2f}…{pocket_d + a.juotos_yla:.2f}, johtotunnelit {w}×{w}")

# ---------------- esikatselu: alapinta ja kaksi leikkausta ----------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

fig, ax = plt.subplots(1, 3, figsize=(15, 6.2))
def section(axis_i, ax_, title):
    """Leikkaus tasolla x=0 (axis_i=0) tai y=0 (axis_i=1): ristikkäistaso, piirretään poikkileikkauspolygonit."""
    m = part.rotate([0, 90, 0]) if axis_i == 0 else part.rotate([90, 0, 0])
    # rotate niin, että leikkaustaso on z=0: x=0 -> rotate y 90 (x->-z), y=0 -> rotate x 90 (y->z)
    cs = m.slice(0.0)
    for poly in cs.to_polygons():
        P = np.asarray(poly)
        if axis_i == 0:   # pisteet (z', y) missä z' = -?; muunnetaan takaisin (y, z)
            yy, zz = P[:, 1], P[:, 0]
        else:
            yy, zz = P[:, 0], -P[:, 1]
        ax_.fill(np.r_[yy, yy[0]], np.r_[zz, zz[0]], color="#e2c79c", ec="k", lw=0.8)
    ax_.set_aspect("equal"); ax_.grid(alpha=0.3); ax_.set_title(title)
section(1, ax[0], "leikkaus y = 0 (johtotunnelit ±X)")
ax[0].set_xlabel("X"); ax[0].set_ylabel("Z")
section(0, ax[1], "leikkaus x = 0")
ax[1].set_xlabel("Y"); ax[1].set_ylabel("Z")
# kytkin ja painike leikkauksiin
for i, (wx, label) in enumerate(((sx, "X"), (sy, "Y"))):
    ax[i].add_patch(Rectangle((-wx / 2, -a.ulkonema + a.nappi), wx, body, fc="#cfe3f5", ec="#2f6fa8", alpha=0.9))
    ax[i].add_patch(Rectangle((-0.75, -a.ulkonema), 1.5, a.nappi, fc="#2f6fa8"))
# alapinta
cs = part.slice(0.05)
cs2 = part.slice(pocket_d - a.jalka + 0.3)
for poly in cs2.to_polygons():
    P = np.asarray(poly)
    ax[2].plot(np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]], color='#c25a00', lw=0.8, ls='--')
for poly in cs.to_polygons():
    P = np.asarray(poly)
    ax[2].fill(np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]], color="#e2c79c", ec="k", lw=0.8)
ax[2].add_patch(Rectangle((-sx / 2, -sy / 2), sx, sy, fc="#cfe3f5", ec="#2f6fa8", alpha=0.8))
ax[2].set_aspect("equal"); ax[2].grid(alpha=0.3); ax[2].set_title("alapinta (z = 0,05); katkoviiva = juotos- ja johtotaso")
fig.suptitle(f"Kytkinvarsi v1 ({a.varsi}): pää Ø{a.d_paa:g} × {HP:g}, tasku {sx + 2 * v:.2f}×{sy + 2 * v:.2f}×{pocket_d:.2f},"
             f" painike {a.ulkonema} ulkona, johtokanavat {w}", fontsize=12)
plt.tight_layout(); plt.savefig("kytkinvarsi_v1.png", dpi=110)
print("kytkinvarsi_v1.png")
