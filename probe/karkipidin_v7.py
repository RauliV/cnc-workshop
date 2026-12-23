#!/usr/bin/env -S ${HOME}/.venv/cad/bin/python
# Kärjen pidin v7 kytkinvarsi v7:lle (13.11.2026, Rauli): lyhyempi kierre ja kärkeä kohti ohenevaa kartiota.
# v6:sta: kierre 12 -> 9 (helmassa 5-6, lukitusmutteri 3), kuusio pois, kierteen alla kartio O14 -> O6,5,
# avainpinnat (avainväli 10) syntyvät kartion yläpäähän automaattisesti. Korjattu v6:n virhe: ohjausreikä
# O3,1 jäi syntymättä, koska vapaa reikä O3,6 leikattiin koko pituudelta. Nyt O3,6 vain ohjaimen yläpuolella.
# Kuormat pienet (jousi 3-4 N), linjaus tulee lukitusmutterin esijännityksestä, ei kierteen pituudesta.
# Sisällä: kauluskolo (O6 + välys), 90-kartioistukka kauluksen 45-viisteelle, ohjausreikä O3,1 alapäässä.
# Z0 = pitimen yläpinta (= kauluksen yläpinta levossa + kaulus_yli). Tulostus kartion pää alustalla.
import argparse, math, struct
import numpy as np
from manifold3d import Manifold, CrossSection, set_circular_segments

set_circular_segments(96)
ap = argparse.ArgumentParser()
ap.add_argument("--kierre", type=float, nargs=2, default=[14.0, 1.5])
ap.add_argument("--kierre-vara", type=float, default=0.2, help="ulkokierre näin paljon pienempi (tulostus)")
ap.add_argument("--kierre-pit", type=float, default=9.0, help="helma ~5-6 + lukitusmutteri ~3")
ap.add_argument("--kartio-pit", type=float, default=6.0, help="kartion pituus kierteen alla")
ap.add_argument("--paa-d", type=float, default=6.5, help="kartion halkaisija alapäässä")
ap.add_argument("--avainvali", type=float, default=10.0, help="avainpinnat kartion yläpäähän (0 = ei)")
ap.add_argument("--kaulus", type=float, nargs=2, default=[6.0, 1.5], help="kärjen kaulus O ja paksuus")
ap.add_argument("--kaulus-viiste", type=float, default=0.6)
ap.add_argument("--kaulus-valys", type=float, default=0.2, help="kauluskolo / sivu")
ap.add_argument("--kaulus-yli", type=float, default=0.5, help="kauluksen yläpinta pitimen yläpinnan yläpuolella levossa")
ap.add_argument("--ohjain", type=float, nargs=2, default=[3.1, 6.0], help="ohjausreikä O ja pituus alapäästä")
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
chf = TP * 0.6                                  # yläpään viiste (kierteen aloitus)
thr = thr - (Manifold.cylinder(chf, rmax + 2) - Manifold.cylinder(chf, rmax, rmin - 0.1)).translate([0, 0, -chf + 0.001])
r_top = rmin - 0.05
HK = a.kartio_pit
ZB = -LT - HK                                   # alapinta
taper = Manifold.cylinder(HK + 0.01, a.paa_d / 2, r_top).translate([0, 0, ZB])
if a.avainvali > 0:
    taper = taper ^ Manifold.cube([a.avainvali, 4 * rmax, HK + 0.02]).translate([-a.avainvali / 2, -2 * rmax, ZB])
part = thr + taper

# sisäpuoli
dk, hk = a.kaulus
vv = a.kaulus_viiste
rk = dk / 2 + a.kaulus_valys
z_coll_bot = a.kaulus_yli - hk                  # kauluksen alapinta levossa
dp = dk / 2 - vv - rk - z_coll_bot              # kauluskolon suora osa: 45-viiste osuu 90-kartioon
assert dp >= 0, dp
if dp > 0:
    part = part - Manifold.cylinder(dp + 0.01, rk).translate([0, 0, -dp])
zc = -dp
cone_h = rk - a.vapaa / 2
part = part - Manifold.cylinder(cone_h + 0.01, a.vapaa / 2, rk).translate([0, 0, zc - cone_h])
dg, lg = a.ohjain
zo = ZB + lg                                    # ohjaimen yläpää
assert zo < zc - cone_h, "ohjain ulottuu istukkaan"
part = part - Manifold.cylinder(zc - cone_h - zo + 0.01, a.vapaa / 2).translate([0, 0, zo])   # vapaa reikä
part = part - Manifold.cylinder(lg + 0.02, dg / 2).translate([0, 0, ZB - 0.01])               # ohjausreikä
part = part - Manifold.cylinder(0.4, dg / 2 + 0.4, dg / 2).translate([0, 0, ZB - 0.001])      # sisäänmenoviiste
seina = a.paa_d / 2 - dg / 2

mesh = part.to_mesh()
V = np.asarray(mesh.vert_properties)[:, :3]; T = np.asarray(mesh.tri_verts)
out = "karkipidin_v7.stl"
with open(out, "wb") as f:
    f.write(b"karkipidin_v7".ljust(80, b" ")); f.write(struct.pack("<I", len(T)))
    for t in T:
        p = V[t]; n = np.cross(p[1] - p[0], p[2] - p[0]); L = np.linalg.norm(n)
        f.write(struct.pack("<12fH", *(n / L if L > 0 else n), *p[0], *p[1], *p[2], 0))
bb = part.bounding_box()
dz_av = (a.avainvali / 2 - a.paa_d / 2) / (r_top - a.paa_d / 2) * HK if a.avainvali else 0
print(f"{out}: {len(T)} kolmiota, tilavuus {part.volume():.0f} mm³, laatikko {np.round(bb, 2).tolist()}, genus {part.genus()}")
print(f"pituus {-ZB:.1f}: kierre M{TD:g}x{TP:g} ({2*rmax:.2f}) {LT:g} + kartio O{2*r_top:.2f} -> O{a.paa_d:g} x {HK:g}")
if a.avainvali:
    print(f"avainpinnat {a.avainvali:g}: Z {ZB + dz_av:.2f}..{-LT:.2f} (pituus {-LT - (ZB + dz_av):.2f})")
print(f"ohjausreikä O{dg} x {lg:g} (Z {ZB:.1f}..{zo:.1f}), seinämä alapäässä {seina:.2f}, vapaa O{a.vapaa} yläpuolella")
print(f"kaulus istuu: alapinta Z {z_coll_bot:.2f}, yläpinta Z {z_coll_bot + hk:.2f}, kolo {dp:.2f}")
print(f"kärjen varsi+kartio kauluksen alta: {z_coll_bot - ZB + a.ulos:.1f} mm (ulos {a.ulos})")

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(11, 7))
for P in part.rotate([90, 0, 0]).slice(0.0).to_polygons():
    P = np.asarray(P); ax[0].fill(np.r_[P[:, 0], P[0, 0]], np.r_[-P[:, 1], -P[0, 1]], color="#e2c79c", ec="k", lw=0.8)
zb = z_coll_bot
tip = [(-dk/2+vv, zb), (-dk/2, zb+vv), (-dk/2, zb+hk), (dk/2, zb+hk), (dk/2, zb+vv), (dk/2-vv, zb),
       (1.5, zb), (1.5, ZB - a.ulos + 1.3), (0, ZB - a.ulos), (-1.5, ZB - a.ulos + 1.3), (-1.5, zb)]
T_ = np.array(tip); ax[0].fill(T_[:, 0], T_[:, 1], color="#b8c4cc", ec="#333", lw=0.8, alpha=0.9)
ax[0].set_aspect("equal"); ax[0].grid(alpha=0.3); ax[0].set_title("leikkaus y = 0 + kärki (harmaa)")
for z_, st in ((ZB + 0.2, None), (-LT - 0.8, "--"), (-3.0, ":")):
    for P in part.slice(z_).to_polygons():
        P = np.asarray(P)
        if st is None:
            ax[1].fill(np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]], color="#e2c79c", ec="k", lw=0.8)
        else:
            ax[1].plot(np.r_[P[:, 0], P[0, 0]], np.r_[P[:, 1], P[0, 1]], color="#c25a00", lw=0.8, ls=st)
ax[1].set_aspect("equal"); ax[1].grid(alpha=0.3)
ax[1].set_title("alapinta; -- avainpinnat, : kierre")
fig.suptitle(f"Kärjen pidin v7: M{TD:g}x{TP:g} ulko ({2*rmax:.1f}) x {LT:g} + kartio -> O{a.paa_d:g}, "
             f"avainväli {a.avainvali:g}, pituus {-ZB:.1f}, ohjain O{dg} x {lg:g}, kärki ulkona {a.ulos:g}", fontsize=11)
plt.tight_layout(); plt.savefig("karkipidin_v7.png", dpi=110); print("karkipidin_v7.png")
