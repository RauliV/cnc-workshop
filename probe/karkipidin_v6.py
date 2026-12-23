#!/usr/bin/env -S ${HOME}/.venv/cad/bin/python
# Kärjen pidin kytkinvarsi v6:lle (12.11.2026, Rauli): ulkokierre M14×1,5, ruuvataan varren helman sisäkierteeseen.
# Kierre säätää kärjen kauluksen ja painikkeen välin (1/30 kierros = 0,05 mm), lukitus M14×1,5-mutterilla helman alla.
# Sisällä: kauluskolo (Ø6 + välys), 90°-kartioistukka kauluksen 45°-viisteelle, ohjausreikä Ø3,1 (kalvitaan
# varren mukaan) ja väljempi reikä sen yläpuolella. Alapäässä kuusio avaimelle.
# Z0 = pitimen yläpinta (= kauluksen yläpinta levossa). Tulostus kuusiopää alustalla, ei tukia.
import argparse, math, struct
import numpy as np
from manifold3d import Manifold, CrossSection, set_circular_segments

set_circular_segments(96)
ap = argparse.ArgumentParser()
ap.add_argument("--kierre", type=float, nargs=2, default=[14.0, 1.5])
ap.add_argument("--kierre-vara", type=float, default=0.2, help="ulkokierre näin paljon pienempi (tulostus)")
ap.add_argument("--kierre-pit", type=float, default=12.0, help="helma 8 + lukitusmutteri ~4")
ap.add_argument("--kuusio", type=float, nargs=2, default=[12.0, 3.0], help="kuusion avainväli ja korkeus")
ap.add_argument("--kaulus", type=float, nargs=2, default=[6.0, 1.5], help="kärjen kaulus Ø ja paksuus")
ap.add_argument("--kaulus-viiste", type=float, default=0.6)
ap.add_argument("--kaulus-valys", type=float, default=0.2, help="kauluskolo / sivu")
ap.add_argument("--kaulus-yli", type=float, default=0.5, help="kauluksen yläpinta pitimen yläpinnan yläpuolella levossa (pidin ei osu varren pintaan)")
ap.add_argument("--ohjain", type=float, nargs=2, default=[3.1, 6.0], help="ohjausreikä Ø ja pituus alapäästä")
ap.add_argument("--vapaa", type=float, default=3.6, help="reikä ohjaimen yläpuolella")
ap.add_argument("--ulos", type=float, default=4.0, help="kärjen varsi + kartio pitimen alapuolella")
a = ap.parse_args()

TD, TP = a.kierre
rmax = (TD - a.kierre_vara) / 2
rmin = rmax - 5 / 8 * 0.866025 * TP
c, rt = TP / 8, TP / 4
def prof(u):
    u = u % TP
    d0 = min(u, TP - u)
    if d0 <= c / 2: return rmax
    if d0 >= TP / 2 - rt / 2: return rmin
    return rmax - (d0 - c / 2) / (TP / 2 - rt / 2 - c / 2) * (rmax - rmin)
pts = []
for i in range(360):
    th = 2 * math.pi * i / 360
    r = prof(-th / (2 * math.pi) * TP)
    pts.append((r * math.cos(th), r * math.sin(th)))
LT = a.kierre_pit
thr = Manifold.extrude(CrossSection([pts]), LT, int(LT / TP * 48), LT / TP * 360.0).translate([0, 0, -LT])
# yläpään viiste (kierteen aloitus)
chf = TP * 0.6
thr = thr - (Manifold.cylinder(chf, rmax + 2) - Manifold.cylinder(chf, rmax, rmin - 0.1)).translate([0, 0, -chf + 0.001])

af, hh = a.kuusio
hexr = af / 2 / math.cos(math.pi / 6)
hexcs = CrossSection([[(hexr * math.cos(math.pi / 3 * k), hexr * math.sin(math.pi / 3 * k)) for k in range(6)]])
hexb = Manifold.extrude(hexcs, hh).translate([0, 0, -LT - hh])
# kuusion kulmiin viisteet (kartio)
hexb = hexb ^ Manifold.cylinder(hh, hexr - 0.3, hexr + 1.5).translate([0, 0, -LT - hh])
part = thr + hexb
ZB = -LT - hh                                # alapinta

# sisäpuoli
dk, hk = a.kaulus
vv = a.kaulus_viiste
rk = dk / 2 + a.kaulus_valys
z_coll_bot = a.kaulus_yli - hk                      # kauluksen alapinta levossa
# 45°-viiste r = (dk/2 - vv) + (z - zb) osuu 90°-kartioon r = rk + dp + z, kun dp = dk/2 - vv - rk - zb
dp = dk / 2 - vv - rk - z_coll_bot                  # kauluskolon (suora osa) syvyys
assert dp >= 0, dp
if dp > 0:
    part = part - Manifold.cylinder(dp + 0.01, rk).translate([0, 0, -dp])
zc = -dp
cone_h = rk - a.vapaa / 2
part = part - Manifold.cylinder(cone_h + 0.01, a.vapaa / 2, rk).translate([0, 0, zc - cone_h])
part = part - Manifold.cylinder(-ZB, a.vapaa / 2).translate([0, 0, ZB])            # vapaa reikä
dg, lg = a.ohjain
part = part - Manifold.cylinder(lg + 0.01, dg / 2).translate([0, 0, ZB - 0.005])  # ohjausreikä alapäässä
part = part - Manifold.cylinder(0.4, dg / 2 + 0.4, dg / 2).translate([0, 0, ZB - 0.001])

mesh = part.to_mesh()
V = np.asarray(mesh.vert_properties)[:, :3]; T = np.asarray(mesh.tri_verts)
out = "karkipidin_v6.stl"
with open(out, "wb") as f:
    f.write(b"karkipidin_v6".ljust(80, b" ")); f.write(struct.pack("<I", len(T)))
    for t in T:
        p = V[t]; n = np.cross(p[1] - p[0], p[2] - p[0]); L = np.linalg.norm(n)
        f.write(struct.pack("<12fH", *(n / L if L > 0 else n), *p[0], *p[1], *p[2], 0))
bb = part.bounding_box()
print(f"{out}: {len(T)} kolmiota, tilavuus {part.volume():.0f} mm³, laatikko {np.round(bb, 2).tolist()}, genus {part.genus()}")
print(f"pituus {-ZB:.1f}: kierre M{TD:g}x{TP:g} ({2*rmax:.2f}) {LT:g} + kuusio {af:g} x {hh:g}")
print(f"kaulus istuu: alapinta Z {z_coll_bot:.2f}, yläpinta Z {z_coll_bot + hk:.2f} (pitimen yläpinta 0), kolo {dp:.2f}")
print(f"kärjen kokonaispituus {hk + (z_coll_bot - ZB) + a.ulos:.1f}")
print(f"kärjen varsi+kartio kauluksen alta: {z_coll_bot - ZB + a.ulos:.1f} mm (ulos {a.ulos})")

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(11, 7))
for P in part.rotate([90, 0, 0]).slice(0.0).to_polygons():
    P = np.asarray(P); ax[0].fill(np.r_[P[:, 0], P[0, 0]], np.r_[-P[:, 1], -P[0, 1]], color="#e2c79c", ec="k", lw=0.8)
# kärki
zb = z_coll_bot
tip = [(-dk/2+vv, zb), (-dk/2, zb+vv), (-dk/2, zb+hk), (dk/2, zb+hk), (dk/2, zb+vv), (dk/2-vv, zb),
       (1.5, zb), (1.5, ZB - a.ulos + 1.3), (0, ZB - a.ulos), (-1.5, ZB - a.ulos + 1.3), (-1.5, zb)]
T_ = np.array(tip); ax[0].fill(T_[:, 0], T_[:, 1], color="#b8c4cc", ec="#333", lw=0.8, alpha=0.9)
ax[0].set_aspect("equal"); ax[0].grid(alpha=0.3); ax[0].set_title("leikkaus + kärki (harmaa)")
for P in part.slice(ZB + 0.2).to_polygons():
    P = np.asarray(P); ax[1].fill(np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]], color="#e2c79c", ec="k", lw=0.8)
for P in part.slice(-3.0).to_polygons():
    P = np.asarray(P); ax[1].plot(np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]], color="#c25a00", lw=0.8, ls="--")
ax[1].set_aspect("equal"); ax[1].grid(alpha=0.3); ax[1].set_title("alapinta + kierre (katkoviiva)")
fig.suptitle(f"Kärjen pidin v6: M{TD:g}×{TP:g} ulko ({2*rmax:.1f}) × {LT:g}, kuusio {af:g}, pituus {-ZB:.1f}, "
             f"ohjain Ø{dg} × {lg:g}, kärki ulkona {a.ulos:g}", fontsize=11)
plt.tight_layout(); plt.savefig("karkipidin_v6.png", dpi=110); print("karkipidin_v6.png")
