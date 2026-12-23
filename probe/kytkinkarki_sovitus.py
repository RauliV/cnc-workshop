#!/usr/bin/env -S ${HOME}/.venv/cad/bin/python
# Kärjen (v1-luonnos) sovitus nykyiseen kytkinvarteen v4 (11.11.2026): leikkaus y = 0 STL:stä, kytkin, kärki.
# z = 0 pään alapinta, z ylöspäin. -> kytkinkarki_sovitus.png
import math, struct, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon

def stl_tris(p):
    b = open(p, "rb").read(); n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("x", "<u2")]))
    return a["v"].reshape(-1, 3, 3)

def section_y0(T):
    segs = []
    for t in T:
        y = t[:, 1]; pts = []
        for i in range(3):
            p, q = t[i], t[(i + 1) % 3]
            if (p[1] > 0) != (q[1] > 0):
                s = p[1] / (p[1] - q[1]); r = p + s * (q - p); pts.append((r[0], r[2]))
        if len(pts) == 2: segs.append(pts)
    return segs

ULK, GAP, NAPPI, POCKET = 0.3, 0.05, 0.5, 1.7      # v4: painike 0,3 pään alla, taskun syvyys 2,0-0,3
z0 = -(ULK + GAP)                                    # kauluksen yläpinta
COLH, CH, RC, R = 1.5, 0.6, 3.0, 1.5
L_CYL, L_CONE, RR = 13.0, 2.4, 0.5                   # luonnos: 8,6..21,6 lieriö, kartio 60° + R0,5 -> 24,0

def tip():
    zc_top, zc_bot = z0, z0 - COLH
    zt = zc_bot - L_CYL; zend = zt - L_CONE
    ha = math.radians(30); zc = zend + RR / math.sin(ha) - 0 * RR
    zc = zend + RR                                    # pallon keskiö
    pr = [(RC, zc_top), (RC, zc_bot + CH), (RC - CH, zc_bot), (R, zc_bot), (R, zt)]
    # kartio tangentti R0,5-palloon
    tx = RR * math.cos(ha); tz = zc - RR * math.sin(ha)
    pr += [(tx, tz)] + [(RR * math.sin(t), zc - RR * math.cos(t)) for t in np.linspace(math.pi / 2 - ha, 0, 8)]
    left = [(-x, z) for x, z in reversed(pr)]
    return pr + left[1:]

fig, ax = plt.subplots(1, 2, figsize=(14, 8.5), gridspec_kw={"width_ratios": [1, 1.25]})
segs = section_y0(stl_tris("kytkinvarsi_v4_teras.stl"))
for a_, lim in ((ax[0], (-7.5, 7.5, -17.5, 11)), (ax[1], (-4.2, 4.2, -2.6, 2.4))):
    for s in segs:
        a_.plot([s[0][0], s[1][0]], [s[0][1], s[1][1]], color="#7a5a20", lw=1.0)
    a_.add_patch(Rectangle((-2.0, -ULK + NAPPI), 4.0, POCKET + ULK - NAPPI, fc="#cfe3f5", ec="#2f6fa8"))   # kytkimen runko
    a_.add_patch(Rectangle((-0.75, -ULK), 1.5, NAPPI, fc="#2f6fa8"))                                        # painike
    a_.add_patch(Polygon(tip(), closed=True, fc="#c9ced6", ec="#333", lw=1))
    a_.set_xlim(lim[0], lim[1]); a_.set_ylim(lim[2], lim[3]); a_.set_aspect("equal"); a_.grid(alpha=0.3)
    a_.axhline(0, color="#999", lw=0.6, ls=":")
ax[0].set_title("Kytkinvarsi v4 (leikkaus y = 0) + alu-kärki v1-luonnoksen mitoin")
ax[0].annotate("pää Ø10 (v4), ei kierrettä:\npitimen kiinnitys avoinna", (5, 5), (5.3, 8.5), fontsize=9, ha="left", arrowprops=dict(arrowstyle="->"))
ax[0].annotate("kaulus Ø6 × 1,5\n45°-viiste 0,6", (3, z0 - 0.8), (4.0, -4.5), fontsize=9, arrowprops=dict(arrowstyle="->"))
ax[0].annotate("varsi Ø3,0\n(pitimen ohjausreikä Ø3,1,\nkalvitaan varren mukaan)", (1.5, -8), (2.6, -10.5), fontsize=9, arrowprops=dict(arrowstyle="->"))
ax[0].annotate("60°-kartio, pää R0,5\nkärki yhteensä 15,4", (0.3, z0 - 15.2), (1.8, -16.8), fontsize=9, arrowprops=dict(arrowstyle="->"))
ax[1].set_title("Detalji: painike, väli ja vaste")
ax[1].annotate("", (3.6, -ULK), (3.6, z0), arrowprops=dict(arrowstyle="<->", color="#c33"))
ax[1].text(3.7, -0.42, "väli 0,05", color="#c33", fontsize=9, va="center")
ax[1].annotate("", (-3.6, 0), (-3.6, z0), arrowprops=dict(arrowstyle="<->", color="#1c7c3a"))
ax[1].text(-4.1, -0.9, "kärjen liike\nvasteeseen 0,35\n(painikkeen\nliike 0,3)", color="#1c7c3a", fontsize=8.5, ha="left", va="top")
ax[1].annotate("vaste: kaulus osuu pään\nalapintaan taskun ympärillä", (2.7, 0.0), (1.2, 1.6), fontsize=9, arrowprops=dict(arrowstyle="->"))
ax[1].annotate("tact 3×4×2, painike\n0,3 pään alla", (0.6, -0.1), (-3.9, 1.6), fontsize=9, arrowprops=dict(arrowstyle="->"))
ax[1].text(-4.1, -2.45, "Avoinna: laukeaako kytkin selvästi ennen vastetta (kytkintesti.py voima).\nJos ei, v4 --ulkonema suuremmaksi.", fontsize=8.5, color="#c25a00")
fig.suptitle("Alu-kärjen sovitus nykyiseen kytkinvarteen v4 (11.11.2026)", fontsize=13)
plt.tight_layout(); plt.savefig("kytkinkarki_sovitus.png", dpi=110); print("kytkinkarki_sovitus.png")
