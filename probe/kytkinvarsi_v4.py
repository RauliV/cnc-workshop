#!/usr/bin/env -S ${HOME}/.venv/cad/bin/python
# Kytkinvarsi v4 (11.11.2026): kytkinproben ensimmäinen toimintakoe. Ø3,175-varsi karan holkkiin ja päässä
# upotus 3×4×2-tact-kytkimelle (välys 0,2) painike alaspäin. Navat: kuorittu johdin (0,7) kulkee Y-suunnassa
# kytkimen jalkojen yli (jalat rungon pohjan tasolla päädyissä, pohja ylöspäin taskussa) ja painaa ne kiinni.
# Johtimet pitävät samalla kytkimen taskussa. Päädyissä ikkunat kyljen läpi: jalan ja johtimen päälle tinaköntsä.
# Johdin työnnetään +Y-kyljen holkista sisään ja tulee ulos −Y-kyljestä. Holkki ottaa kuoren (Ø2,5).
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
ap.add_argument("--valys", type=float, default=0.2, help="taskun välys / sivu (v1: 0,1)")
ap.add_argument("--johdin", type=float, default=1.0, help="kuoritun johtimen reikä mallissa (johdin 0,7; 0,6-suuttimella reikä tulostuu n. 0,3-0,4 pienemmäksi)")
ap.add_argument("--johdin-x", type=float, default=None, help="johtimen keskiö X (oletus jalan keskikohta sx/2 + jalka/2)")
ap.add_argument("--jalka", type=float, default=0.5, help="jalan ulkonema kytkimen rungon päädystä")
ap.add_argument("--jalka-h", type=float, default=0.5, help="jalkojen tila rungon pohjan alapuolella (taskun syvennys päädyissä)")
ap.add_argument("--puristus", type=float, default=0.05, help="johdin painaa jalkaa näin paljon (taskun pohjan alapuolelle)")
ap.add_argument("--ikkuna", type=float, default=1.6, help="tinausikkunan leveys Y:ssä (0 = ei ikkunaa)")
ap.add_argument("--johdin-z", type=float, default=None, help="johtimen keskiö Z (oletus: johtimen 0,7 alapinta = taskun pohja - puristus)")
ap.add_argument("--kuori", type=float, default=2.7, help="kuoren reikä holkissa (kuori Ø2,5)")
ap.add_argument("--holkki", type=float, default=4.5, help="holkin ulkohalkaisija")
ap.add_argument("--holkki-l", type=float, default=4.0, help="holkin ulkonema kyljestä")
ap.add_argument("--kuori-z", type=float, default=None, help="kuoren keskiö Z holkissa (oletus = johdin: suora linja)")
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
# jalkojen tila päädyissä rungon pohjan tasolla
jl, jh = a.jalka, a.jalka_h
part = part - cube(-sx / 2 - jl - v, -sy / 2 - v, pocket_d - jh, sx / 2 + jl + v, sy / 2 + v, pocket_d)
# johtimet jalkojen yli: Y-suuntainen reikä, jonka yläreuna on johtimen 0,7 yläpinnassa -> johdin painaa jalkaa.
# Tulostunut reikä on mallia pienempi, jolloin puristus kasvaa hieman. Linja on suora: kuorireikä samalla akselilla.
dw = a.johdin
xw = sx / 2 + jl / 2 if a.johdin_x is None else a.johdin_x
zw = (pocket_d - a.puristus + 0.7 - dw / 2) if a.johdin_z is None else a.johdin_z
zi, Dk, Dh, Lh = (zw if a.kuori_z is None else a.kuori_z), a.kuori, a.holkki, a.holkki_l
y_in = sy / 2 + v + 0.4          # viiston osan alku (taskun +Y-seinän takana)
y_k = R - 0.6                    # kuorireiän pohja (kuori päättyy tähän)
def ycyl(d, y0, y1, x, z):
    return Manifold.cylinder(y1 - y0, d / 2).rotate([-90, 0, 0]).translate([x, y0, z])
# holkki: yksi kappale molemmille johdoille (Y-akselin suuntaiset lieriöt + pohja alustaan asti)
part = part + Manifold.batch_hull([ycyl(Dh, R - 1.0, R + Lh, s_ * xw, zi) for s_ in (-1, 1)]
                                  + [cube(-xw - Dh / 2, R - 1.0, 0.0, xw + Dh / 2, R + Lh, 0.01)])
for s_ in (-1, 1):
    x = s_ * xw
    part = part - ycyl(dw, -R - 1, y_in, x, zw)                       # suora osa, läpi −Y-kyljestä
    part = part - Manifold.batch_hull([ycyl(dw, y_in - 0.01, y_in, x, zw), ycyl(dw, y_k, y_k + 0.01, x, zi)])  # viisto
    part = part - ycyl(Dk, y_k, R + Lh + 1, x, zi)                     # kuori holkissa
    part = part - ycyl(dw, y_k - 0.2, y_k + 0.5, x, zi)               # liitos

# tinausikkunat: päädyistä kyljen läpi jalan ja johtimen kohdalle (kolvi sisään X-suunnasta)
if a.ikkuna > 0:
    for s_ in (-1, 1):
        xa, xb = s_ * (sx / 2 + v), s_ * (R + 1)
        part = part - cube(min(xa, xb), -a.ikkuna / 2, pocket_d - jh, max(xa, xb), a.ikkuna / 2, zw + dw / 2 + 0.3)

part = part ^ cube(-50, -50, 0.0, 50, 50, 100)        # holkki ei saa ulottua pään alapinnan alle
mesh = part.to_mesh()
V = np.asarray(mesh.vert_properties)[:, :3]
T = np.asarray(mesh.tri_verts)
out = f"kytkinvarsi_v4_{a.varsi}.stl"
with open(out, "wb") as f:
    f.write(b"kytkinvarsi_v4".ljust(80, b" ")); f.write(struct.pack("<I", len(T)))
    for t in T:
        p = V[t]; n = np.cross(p[1] - p[0], p[2] - p[0]); L = np.linalg.norm(n)
        n = n / L if L > 0 else n
        f.write(struct.pack("<12fH", *n, *p[0], *p[1], *p[2], 0))
bb = part.bounding_box()
print(f"{out}: {len(T)} kolmiota, tilavuus {part.volume():.0f} mm³, laatikko {np.round(bb, 2).tolist()}, genus {part.genus()}")
print(f"tasku {sx + 2 * v:.2f} × {sy + 2 * v:.2f} × {pocket_d:.2f}, painike ulkona {a.ulkonema}, johtimet jalkojen yli X ±{xw:.2f} Z {zw:.2f} (Ø{dw}), jalkatila {jl}×{jh}, ikkuna {a.ikkuna}, holkit Ø{Dh} kuori Ø{Dk} Z {zi:.2f}")

# ---------------- esikatselu: alapinta ja kaksi leikkausta ----------------
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

fig, ax = plt.subplots(1, 4, figsize=(20, 6.2))
def section(axis_i, ax_, title, off=0.0):
    """Leikkaus tasolla x=0 (axis_i=0) tai y=0 (axis_i=1): ristikkäistaso, piirretään poikkileikkauspolygonit."""
    m = part.translate([-off, 0, 0]).rotate([0, 90, 0]) if axis_i == 0 else part.rotate([90, 0, 0])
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
section(1, ax[0], "leikkaus y = 0")
ax[0].set_xlabel("X"); ax[0].set_ylabel("Z")
section(0, ax[1], "leikkaus x = 0")
ax[1].set_xlabel("Y"); ax[1].set_ylabel("Z")
# kytkin ja painike leikkauksiin
for i, (wx, label) in enumerate(((sx, "X"), (sy, "Y"))):
    ax[i].add_patch(Rectangle((-wx / 2, -a.ulkonema + a.nappi), wx, body, fc="#cfe3f5", ec="#2f6fa8", alpha=0.9))
    ax[i].add_patch(Rectangle((-0.75, -a.ulkonema), 1.5, a.nappi, fc="#2f6fa8"))
# alapinta
cs = part.slice(0.05)
cs2 = part.slice(zw)
for poly in cs2.to_polygons():
    P = np.asarray(poly)
    ax[2].plot(np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]], color='#c25a00', lw=0.8, ls='--')
for poly in cs.to_polygons():
    P = np.asarray(poly)
    ax[2].fill(np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]], color="#e2c79c", ec="k", lw=0.8)
ax[2].add_patch(Rectangle((-sx / 2, -sy / 2), sx, sy, fc="#cfe3f5", ec="#2f6fa8", alpha=0.8))
ax[2].set_aspect("equal"); ax[2].grid(alpha=0.3); ax[2].set_title("alapinta (z = 0,05); katkoviiva = johdintaso")
fig.suptitle(f"Kytkinvarsi v4 ({a.varsi}): pää Ø{a.d_paa:g} × {HP:g}, tasku {sx + 2 * v:.2f}×{sy + 2 * v:.2f}×{pocket_d:.2f},"
             f" painike {a.ulkonema} ulkona, johtimet Ø{dw} jalkojen yli, tinausikkunat", fontsize=12)
section(0, ax[3], f"leikkaus x = {xw:.2f} (johdin, holkki)", xw)
ax[3].set_xlabel("Y"); ax[3].set_ylabel("Z")
plt.tight_layout(); plt.savefig("kytkinvarsi_v4.png", dpi=110)
print("kytkinvarsi_v4.png")
