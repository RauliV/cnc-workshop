#!/usr/bin/env -S ${HOME}/.venv/cad/bin/python
# v7 (13.11.2026, Rauli): johtimet juotetaan kytkimen jalkoihin ennen asennusta (v6:n tinausikkunoihin ei
# mahtunut kolvi). Johdinreiät -> alhaalta avoimet urat +Y-kylkeen ja lovet helman seinämän läpi: juotettu kytkin
# johtimineen työnnetään taskuun alhaalta, johtimet nousevat uria pitkin. Tinausikkunat pois. Helma 8 -> 6
# (pidin v7: kierre 9, helmassa 5, lukitusmutteri 3). Urat aukeavat tulostusasennossa ylöspäin: ei tukia.
# v6 (12.11.2026, Rauli): pää jatkuu kytkimen suuntaan onttona helmana, jonka SISÄPINNASSA M14×1,5-kierre.
# Teränpidin ruuvataan helmaan ulkokierteellään; kierre säätää kärjen kauluksen ja painikkeen välin
# (1/30 kierros = 0,05 mm), lukitusmutteri pitimen kierteelle. Pää Ø18, jotta tulostus onnistuu yläpinta alustalla ilman ulokkeita (tasku ja helma aukeavat ylöspäin).
# v5 (12.11.2026, Rauli): johdonkuoren holkit pois (johtimena rautalanka, ei kuorta), johdinreikä suoraan läpi.
# Teräksiselle tapille mahdollisimman syvä Ø3,175-reikä: pohja 0,35 johtimien yläpuolella, jotta tappi pysyy suorassa.
# Kytkinvarsi (v4-pohja 11.11.2026): Ø3,175-varsi karan holkkiin ja päässä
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
ap.add_argument("--johdin", type=float, default=0.9, help="johdinuran leveys mallissa (johdin 0,7; ura tulostuu kapeammaksi -> kitkasovite)")
ap.add_argument("--johdin-x", type=float, default=None, help="johtimen keskiö X (oletus jalan keskikohta sx/2 + jalka/2)")
ap.add_argument("--jalka", type=float, default=0.8, help="jalan ulkonema kytkimen rungon päädystä")
ap.add_argument("--jalka-h", type=float, default=None, help="jalkojen tila taskun pohjasta alaspäin; oletus koko syvyys (kytkin siivekkeineen mahtuu alhaalta sisään)")
ap.add_argument("--puristus", type=float, default=0.05, help="johdin painaa jalkaa näin paljon (taskun pohjan alapuolelle)")
ap.add_argument("--ikkuna", type=float, default=0.0, help="tinausikkunan leveys Y:ssä (0 = ei ikkunaa)")
ap.add_argument("--johdin-z", type=float, default=None, help="johtimen keskiö Z (oletus: johtimen 0,7 alapinta = taskun pohja - puristus)")
ap.add_argument("--d-paa", type=float, default=18.0); ap.add_argument("--h-paa", type=float, default=10.0)
ap.add_argument("--d-varsi", type=float, default=3.175); ap.add_argument("--l-varsi", type=float, default=16.0)
ap.add_argument("--reika", type=float, default=3.35, help="teräksisen tapin reikä mallissa (v5:n 3,175 oli ahdas; 0,6-suutin pienentää reikää)")
ap.add_argument("--reika-syv", type=float, default=None, help="oletus: mahdollisimman syvä (pohja 0,35 johtimien yläpuolella)")
ap.add_argument("--helma", type=float, default=6.0, help="ontto jatke pään alapinnasta alaspäin (kierteen pituus)")
ap.add_argument("--kierre", type=float, nargs=2, default=[14.0, 1.5], help="sisäkierre: nimellis-Ø ja nousu")
ap.add_argument("--kierre-vara", type=float, default=0.2, help="sisäkierre näin paljon suurempi (tulostus)")
a = ap.parse_args()

sx, sy, sh = a.sw
body = sh - a.nappi                       # kytkimen runko ilman painiketta
pocket_d = sh - a.ulkonema
R = a.d_paa / 2
HP = a.h_paa

def cube(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

head = Manifold.cylinder(HP, R)
part = head

# --- helma ja sisäkierre (ISO-profiili, oikeakätinen): pultin muoto kierretään pursotuksessa ja vähennetään ---
from manifold3d import CrossSection
TD, TP = a.kierre
rmax = (TD + a.kierre_vara) / 2           # pultin harja = mutterin pohja
H8 = 0.866025 * TP
rmin = rmax - 5 / 8 * H8                  # mutterin sisähalkaisija D1 = D - 1,0825 P
c, rt = TP / 8, TP / 4
def prof(u):
    u = u % TP
    d0 = min(u, TP - u)
    if d0 <= c / 2: return rmax
    if d0 >= TP / 2 - rt / 2: return rmin
    return rmax - (d0 - c / 2) / (TP / 2 - rt / 2 - c / 2) * (rmax - rmin)
NS = 360
pts = []
for i in range(NS):
    th = 2 * math.pi * i / NS
    r = prof(-th / (2 * math.pi) * TP)
    pts.append((r * math.cos(th), r * math.sin(th)))
LH = a.helma
ext = 1.0                                   # pultti jatkuu alle, jotta kierre aukeaa helman päästä
nd = max(8, int((LH + ext) / TP * 48))
bolt = Manifold.extrude(CrossSection([pts]), LH + ext, nd, (LH + ext) / TP * 360.0).translate([0, 0, -LH - ext])
skirt = Manifold.cylinder(LH, R).translate([0, 0, -LH]) - bolt
# sisäänmenoviiste kierteen alkuun
chf = TP * 0.6
skirt = skirt - Manifold.cylinder(chf, rmax + chf, rmax).translate([0, 0, -LH - 0.001])
# ulkoreunan viiste
skirt = skirt - (Manifold.cylinder(0.5, R + 2) - Manifold.cylinder(0.5, R - 0.5, R)).translate([0, 0, -LH])
part = part + skirt
if a.varsi == "tulostettu":
    part = part + Manifold.cylinder(a.l_varsi, a.d_varsi / 2).translate([0, 0, HP])
    # pieni viiste varren juureen ei tarpeen holkin takia; varren pää viisteellä
else:
    pass                                  # reikä leikataan myöhemmin, kun johtimien korkeus tiedetään

v = a.valys
# kytkintasku (X = kytkimen pitkä sivu)
part = part - cube(-sx / 2 - v, -sy / 2 - v, -0.01, sx / 2 + v, sy / 2 + v, pocket_d)
# jalkojen tila päädyissä rungon pohjan tasolla
jl, jh = a.jalka, (pocket_d + 0.01 if a.jalka_h is None else a.jalka_h)
part = part - cube(-sx / 2 - jl - v, -sy / 2 - v, pocket_d - jh, sx / 2 + jl + v, sy / 2 + v, pocket_d)
# johtimet jalkojen yli: Y-suuntainen reikä, jonka yläreuna on johtimen 0,7 yläpinnassa -> johdin painaa jalkaa.
# Tulostunut reikä on mallia pienempi, jolloin puristus kasvaa hieman. Linja on suora: kuorireikä samalla akselilla.
dw = a.johdin
xw = sx / 2 + jl / 2 if a.johdin_x is None else a.johdin_x
zw = (pocket_d - a.puristus + 0.7 - dw / 2) if a.johdin_z is None else a.johdin_z
def ycyl(d, y0, y1, x, z):
    return Manifold.cylinder(y1 - y0, d / 2).rotate([-90, 0, 0]).translate([x, y0, z])
for s_ in (-1, 1):
    x_ = s_ * xw
    # ura: pään alapinnasta (Z0) johtimen tasolle, auki alas, taskusta +Y-kylkeen; yläpää puoliympyrä
    part = part - cube(x_ - dw / 2, sy / 2 + v - 0.01, -0.01, x_ + dw / 2, R + 1, zw)
    part = part - ycyl(dw, sy / 2 + v - 0.01, R + 1, x_, zw)
    # lovi helman seinämän läpi, jotta johdin nousee alhaalta uraan
    part = part - cube(x_ - dw / 2, rmin - 0.5, -LH - 0.01, x_ + dw / 2, R + 1, 0.01)
if a.varsi == "teras":
    z_bot = zw + dw / 2 + 0.35                                     # reiän pohja johtimien yläpuolella
    depth = HP - z_bot if a.reika_syv is None else a.reika_syv
    part = part - Manifold.cylinder(depth + 0.01, a.reika / 2).translate([0, 0, HP - depth])
    part = part - Manifold.cylinder(0.4, a.reika / 2 + 0.4, a.reika / 2).translate([0, 0, HP - 0.4 + 0.001])
    print(f"tapin reikä Ø{a.reika} syvyys {depth:.2f} (pohja Z {HP - depth:.2f})")

# tinausikkunat: päädyistä kyljen läpi jalan ja johtimen kohdalle (kolvi sisään X-suunnasta)
if a.ikkuna > 0:
    for s_ in (-1, 1):
        xa, xb = s_ * (sx / 2 + v), s_ * (R + 1)
        part = part - cube(min(xa, xb), -a.ikkuna / 2, pocket_d - 0.5, max(xa, xb), a.ikkuna / 2, zw + dw / 2 + 0.3)

mesh = part.to_mesh()
V = np.asarray(mesh.vert_properties)[:, :3]
T = np.asarray(mesh.tri_verts)
out = f"kytkinvarsi_v7_{a.varsi}.stl"
with open(out, "wb") as f:
    f.write(b"kytkinvarsi_v7".ljust(80, b" ")); f.write(struct.pack("<I", len(T)))
    for t in T:
        p = V[t]; n = np.cross(p[1] - p[0], p[2] - p[0]); L = np.linalg.norm(n)
        n = n / L if L > 0 else n
        f.write(struct.pack("<12fH", *n, *p[0], *p[1], *p[2], 0))
bb = part.bounding_box()
print(f"{out}: {len(T)} kolmiota, tilavuus {part.volume():.0f} mm³, laatikko {np.round(bb, 2).tolist()}, genus {part.genus()}")
print(f"tasku {sx + 2 * v:.2f} × {sy + 2 * v:.2f} × {pocket_d:.2f}, painike ulkona {a.ulkonema}, johtimet jalkojen yli X ±{xw:.2f} Z {zw:.2f} (Ø{dw}), jalkatila {jl}×{jh}, ikkuna {a.ikkuna}")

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
cs = part.slice(0.05)  # pään alapinta helman sisällä
cs2 = part.slice(zw)
for poly in cs2.to_polygons():
    P = np.asarray(poly)
    ax[2].plot(np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]], color='#c25a00', lw=0.8, ls='--')
for poly in cs.to_polygons():
    P = np.asarray(poly)
    ax[2].fill(np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]], color="#e2c79c", ec="k", lw=0.8)
ax[2].add_patch(Rectangle((-sx / 2, -sy / 2), sx, sy, fc="#cfe3f5", ec="#2f6fa8", alpha=0.8))
ax[2].set_aspect("equal"); ax[2].grid(alpha=0.3); ax[2].set_title("alapinta (z = 0,05); katkoviiva = johdintaso")
fig.suptitle(f"Kytkinvarsi v7 ({a.varsi}): pää Ø{a.d_paa:g} × {HP:g}, helma sisäkierre M{TD:g}×{TP:g} × {a.helma:g}, tasku {sx + 2 * v:.2f}×{sy + 2 * v:.2f}×{pocket_d:.2f},"
             f" painike {a.ulkonema} ulkona, johtimet Ø{dw}", fontsize=12)
section(0, ax[3], f"leikkaus x = {xw:.2f} (johdin)", xw)
ax[3].set_xlabel("Y"); ax[3].set_ylabel("Z")
plt.tight_layout(); plt.savefig("kytkinvarsi_v7.png", dpi=110)
print("kytkinvarsi_v7.png")
