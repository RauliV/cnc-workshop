#!/usr/bin/env python3
"""Kytkinproben alumiinikärjen viimeistely pyöröakselilla (13.11.2026).

Pallopää R1,5875 (O3,175) akselin päällä, A pyörii ja X syöttää kierteenä (kuten a_koelastu.py).
Kärjen muoto alukarki_v6:sta: R0,5-pää, 60-kartio, varsi O3, kauluksen 45-viiste, kaulus O6 x 1,5,
sen takana katkaisu-ura (lopuksi sahataan ja viilataan). Kärki osoittaa vapaaseen päähän (+X).

Ohjelma:
  1. kerrosrouhinta: kerros kerrallaan (ap) aihion nykyisestä muodosta kohti profiilia + vara,
     vain siellä missä ainetta on (ura istukan puolella alkaa isommasta halkaisijasta)
  2. viimeistely: pallon keskiö profiilin offset-käyrällä, pienempi nousu.
Pintanopeus pidetään vakiona: A:n kierrosnopeus lasketaan joka segmentille säteen mukaan
(rajat --rpm-min .. --rpm-max, $113 = 2000 deg/min).

Koordinaatisto G54: X0 = aihion vapaa pää, Y0 = akseli, Z0 = alkuperäisen O30:n yläpinta.
Akselin Z (--akseli-z) tarkistetaan mittaamalla: viimeisen rouhintavedon Z ja mikrometrillä mitattu
halkaisija -> --kalibroi Z D (akseli = Z - D/2).

Käyttö: python3 kytkinkarki.py --aihio-d 12.0 --kalibroi -9.0 12.02 [--ap 0.15] [--oikaisu 1.0]
"""
import argparse, math, os, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "fusion", "alukarki_v6"))
import alukarki_v6 as K  # noqa: E402  (mitat ja profiili samasta lähteestä kuin CAD)

ap = argparse.ArgumentParser()
ap.add_argument("--aihio-d", type=float, required=True, help="rouhitun osan halkaisija nyt (mitattu)")
ap.add_argument("--rouhinta-x", type=float, default=-22.0, help="rouhintavetojen pää (pallon keskiö)")
ap.add_argument("--vanha-d", type=float, default=20.3, help="halkaisija rouhinta-x:n takana")
ap.add_argument("--vanha-x", type=float, default=-25.0, help="vanhojen vetojen pää")
ap.add_argument("--alku-d", type=float, default=30.0)
ap.add_argument("--akseli-z", type=float, default=-15.0, help="akselin Z G54:ssa")
ap.add_argument("--kalibroi", type=float, nargs=2, metavar=("Z", "D"),
                help="vedon Z ja mitattu halkaisija -> akseli-z = Z - D/2")
ap.add_argument("--oikaisu", type=float, default=1.0, help="kärjen pää näin paljon vapaan pään sisällä")
ap.add_argument("--ura", type=float, default=1.25, help="katkaisu-uran pohjan säde (sahataan loppuun)")
ap.add_argument("--vara", type=float, default=0.1, help="rouhinnan viimeistelyvara (säteellä)")
ap.add_argument("--ap", type=float, default=0.2, help="kerrospaksuus paksulla osalla")
ap.add_argument("--ap-ohut", type=float, default=0.15, help="kerrospaksuus --ohut-d:n alapuolella")
ap.add_argument("--ohut-d", type=float, default=6.5, help="halkaisija, jonka alla ohuempi kerros (Rauli 13.11.)")
ap.add_argument("--nousu", type=float, default=0.5, help="rouhinta mm/kierros")
ap.add_argument("--nousu-v", type=float, default=0.25, help="viimeistely mm/kierros")
ap.add_argument("--v", type=float, default=207.0, help="pintanopeus mm/min")
ap.add_argument("--rpm-min", type=float, default=2.2)
ap.add_argument("--rpm-max", type=float, default=5.0)
ap.add_argument("--d-tera", type=float, default=3.175)
ap.add_argument("--seg", type=float, default=0.25, help="segmentin pituus X:ssä")
ap.add_argument("--s", type=int, default=9000)
ap.add_argument("--out", default="kytkinkarki")
a = ap.parse_args()

R = a.d_tera / 2
AX = a.kalibroi[0] - a.kalibroi[1] / 2 if a.kalibroi else a.akseli_z
X_TIP = -a.oikaisu
DX = 0.01

# ---- kärjen profiili (s = etäisyys kärjestä istukkaa kohti, r = säde) ----
pts, arc, zs = K.profiili()                       # (r, z), z0 = kauluksen alapinta, kärki z = -L
L = K.L_KARKI
S_TOP = L + K.H_KAULUS                            # kauluksen yläpinta
def s_of(z): return z + L
poly = []
c_s, rr = s_of(-L + K.R_PAA), K.R_PAA             # kärkipallon keskiö
th0 = math.radians(K.KARTIO / 2)
for th in np.linspace(-math.pi / 2, -th0, 40):    # pallo kärjestä tangenttipisteeseen
    poly.append((c_s + rr * math.sin(th), rr * math.cos(th)))
poly.append((s_of(zs), K.D_VARSI / 2))            # kartio -> varsi
poly += [(s_of(0.0), K.D_VARSI / 2), (s_of(0.0), K.D_KAULUS / 2 - K.VIISTE),
         (s_of(K.VIISTE), K.D_KAULUS / 2), (S_TOP, K.D_KAULUS / 2), (S_TOP, a.ura)]
GW = 2 * R + 0.4                                  # uran leveys: pallo mahtuu pohjalle
S_URA = S_TOP + GW
poly += [(S_URA, a.ura), (S_URA, a.alku_d / 2)]
BIG = a.alku_d / 2

# tiheä näyte (x, r): myös pystysuorat osat pisteinä
samp = []
for (s0, r0), (s1, r1) in zip(poly[:-1], poly[1:]):
    n = max(2, int(math.hypot(s1 - s0, r1 - r0) / 0.005))
    for t in np.linspace(0, 1, n):
        samp.append((X_TIP - (s0 + (s1 - s0) * t), r0 + (r1 - r0) * t))
n_part = len(samp)
for x in np.arange(X_TIP, 3.0 + R, 0.005):        # vapaan pään puoli: kaikki pois (vain tavoitteeksi)
    samp.append((x, 0.0))
for x in np.arange(X_TIP - S_URA, -40, -0.005):   # uran takana ei leikata
    samp.append((x, BIG))
samp = np.array(samp)
# keskiön rajoitukset: kärjen ohi ei ole pintaa (r = 0 -näytteet estäisivät terävän kärjen)
keep = np.ones(len(samp), bool); keep[n_part:n_part + int((3.0 + R - X_TIP) / 0.005) + 1] = False
samp_off = samp[keep]

XG = np.arange(3.0 + R, -30.0, -DX)               # laskentaverkko (pinta)

def target(xs):
    """profiilin säde x:ssä (ylin, pystysuorilla kohdilla)"""
    out = np.zeros_like(xs)
    idx = np.argsort(samp[:, 0])
    sx, sr = samp[idx, 0], samp[idx, 1]
    for i, x in enumerate(xs):
        m = np.abs(sx - x) <= DX / 2 + 1e-9
        out[i] = sr[m].max() if m.any() else np.interp(x, sx, sr)
    return out

def offset(xs, add=0.0):
    """pallon keskiön alin sallittu säde: max_p (r_p + add + sqrt(R^2 - dx^2))"""
    out = np.empty_like(xs)
    for i, x in enumerate(xs):
        d = samp_off[:, 0] - x
        m = np.abs(d) < R
        # ei pintaa pallon alla -> keskiö akselille (pallo poistaa kaiken)
        out[i] = (samp_off[m, 1] + add + np.sqrt(R * R - d[m] ** 2)).max() if m.any() else 0.0
    return out

def envelope(cx, cz, xs):
    """pallon alapinta kulkureitillä (cx, cz) -> leikattu säde verkossa xs (inf = ei kosketa)"""
    out = np.full_like(xs, np.inf)
    for x0, z0 in zip(cx, cz):
        d = xs - x0
        m = np.abs(d) < R
        out[m] = np.minimum(out[m], z0 - np.sqrt(R * R - d[m] ** 2))
    return out

# ---- aihion nykyinen muoto ----
def ball_step(xs, x_end, r_in, r_out):
    """rouhintavedon pään pallomainen siirtymä: r_in kun x > x_end, pallon kaari x_end - R .. x_end"""
    r = np.where(xs > x_end, r_in, r_out)
    d = x_end - xs
    m = (d > 0) & (d < R)
    r[m] = np.minimum(r_out, r_in + R - np.sqrt(R * R - d[m] ** 2))
    return r
stock = np.full_like(XG, a.alku_d / 2)
stock = np.minimum(stock, ball_step(XG, a.vanha_x, a.vanha_d / 2, a.alku_d / 2))
stock = np.minimum(stock, ball_step(XG, a.rouhinta_x, a.aihio_d / 2, a.alku_d / 2))
stock[XG > 0] = 0.0                                # vapaan pään ulkopuolella ei ainetta
stock0 = stock.copy()

TGT = target(XG)
XC = np.arange(2.0, X_TIP - S_URA - 0.2, -a.seg)  # keskiön X-asemat
# uran seinien viereen omat asemat, muuten 0,25-verkko jättää seinille kaistaleet viimeistelyn kannettavaksi
XC = np.unique(np.r_[XC, X_TIP - S_TOP - R - 0.002, X_TIP - S_URA + R + 0.002,
                     X_TIP - S_TOP - R - 0.12, X_TIP - S_URA + R + 0.12])[::-1]
OFF_R = offset(XC, a.vara)                        # rouhinta: profiili + vara
OFF_F = offset(XC, 0.0)                           # viimeistely

def rpm_for(r_cut):
    r_cut = max(r_cut, 0.3)
    return min(a.rpm_max, max(a.rpm_min, a.v / (2 * math.pi * r_cut)))

passes = []                                       # (nimi, [(x, zc, rpm)], nousu)
r_top = stock[(XG <= 0) & (XG > X_TIP - S_URA - R)].max()
layer = r_top - a.ap
while layer > -a.ap:
    Lr = max(layer, 0.0)
    zc = np.maximum(OFF_R, Lr + R)
    env = envelope(XC, zc, XG)
    cut = env < stock - 0.005
    if cut.any():
        # keskiöt, joiden pallo osuu ainekseen
        need = np.zeros(len(XC), bool)
        for i, x0 in enumerate(XC):
            m = np.abs(XG - x0) < R
            need[i] = bool(np.any(cut[m] & (np.abs(XG[m] - x0) < R)))
        # yhtenäiset jaksot, yksi segmentti varaa kumpaankin päähän
        i = 0
        while i < len(XC):
            if not need[i]:
                i += 1; continue
            j = i
            while j + 1 < len(XC) and need[j + 1]:
                j += 1
            i0, j0 = max(0, i - 1), min(len(XC) - 1, j + 1)
            seg = [(XC[k], zc[k], rpm_for(zc[k] - R)) for k in range(i0, j0 + 1)]
            passes.append((f"kerros r {Lr:.2f}", seg, a.nousu))
            env_p = envelope(XC[i0:j0 + 1], zc[i0:j0 + 1], XG)
            stock = np.minimum(stock, np.maximum(env_p, 0.0))
            i = j + 1
    if layer <= 0:
        break
    layer -= a.ap if layer > a.ohut_d / 2 else a.ap_ohut

rough_left = stock.copy()
# viimeistely koko profiilille (pienempi nousu ja tiheät segmentit)
xf = np.arange(2.0, X_TIP - S_URA - 0.2, -a.seg / 5)   # tiheä: jänteen virhe < 2 um
zf = offset(xf, 0.0)
passes.append(("viimeistely", [(x, z, rpm_for(z - R)) for x, z in zip(xf, zf)], a.nousu_v))
final = envelope(xf, zf, XG)
stock = np.minimum(stock, np.maximum(final, 0.0))

# ---- tarkistukset ----
s_grid = X_TIP - XG
part = (s_grid >= 0) & (s_grid <= S_TOP)
gouge = (stock - TGT)[part].min()                 # < 0 = leikattu profiilin alle
left = (stock - TGT)[part & (s_grid < K.L_KARKI - R - 0.05)].max()   # juuren pallopyöristys pois
# kauluksen alapinnan pyöristys vs. pitimen 90-istukka (kartio r = 2,4 - (18 - s), reikä r 1,8)
seat_ok = []
for s, rs in zip(s_grid[part], stock[part]):
    if L - 0.6 - 0.3 <= s < L:
        r_seat = max(1.8, (K.D_KAULUS / 2 - K.VIISTE) - (L - s))
        seat_ok.append(rs - r_seat)
interf = max(seat_ok) if seat_ok else 0.0

# ---- G-koodi ----
lines = [
    "(kytkinkarki: alu-karki pyoroakselilla, pallopaa O3.175)",
    f"(G54: X0 vapaa paa, Y0 akseli, akseli Z {AX:.3f})",
    f"(aihio O{a.aihio_d:g}, karki X {X_TIP:g}..{X_TIP - S_TOP:.2f}, ura r {a.ura:g})",
    f"(ap {a.ap:g}/{a.ap_ohut:g} alle O{a.ohut_d:g} vara {a.vara:g} nousu {a.nousu:g}/{a.nousu_v:g} v {a.v:g} mm/min)",
    "G21 G94",
    "G53 G0 Z-5",
    f"M3 S{a.s}",
    "G4 P3",
]
t_min = 0.0
nseg = 0
for name, seg, pitch in passes:
    x0, z0, _ = seg[0]
    lines += [f"({name})", "G90 G53 G0 Z-5", f"G90 G54 G0 X{x0:.3f} Y0",
              f"G90 G54 G0 Z{AX + z0 - R + a.ap + 0.5:.3f}",
              f"G90 G54 G1 Z{AX + z0 - R:.3f} F50", "G91"]
    xa, za = x0, z0
    for x1, z1, rpm in seg[1:]:
        dx = x1 - xa
        da = abs(dx) / pitch * 360.0
        dz = z1 - za
        F = rpm * 360.0
        lines.append(f"G1 X{dx:.4f} Z{dz:.4f} A{da:.2f} F{F:.0f}")
        t_min += math.sqrt(dx * dx + dz * dz + da * da) / F
        xa, za = x1, z1
        nseg += 1
    lines.append("G90")
lines += ["G90 G53 G0 Z-5", "M5", "M2"]
for s_ in lines:
    assert len(s_) <= 80 and s_.isascii(), s_
nc = a.out + ".nc"
with open(nc, "w") as f:
    f.write("\n".join(lines) + "\n")

n_r = sum(1 for p in passes if p[0] != "viimeistely")
print(f"{nc}: {len(lines)} riviä, {len(passes)} vetoa ({n_r} rouhintaa + viimeistely), {nseg} segmenttiä")
print(f"akseli Z {AX:.3f}, kärki X {X_TIP:g} .. kaulus {X_TIP - S_TOP:.2f}, ura {X_TIP - S_TOP:.2f}..{X_TIP - S_URA:.2f}")
print(f"arvioitu ajoaika {t_min:.0f} min ({t_min / 60:.1f} h) + siirrot")
print(f"tarkistus: syvin ylitys profiilin alle {gouge * 1000:.1f} um, suurin jäännös kärjessä ja varressa (ei juuren R) {left * 1000:.0f} um")
ura = (s_grid > S_TOP + 0.05) & (s_grid < S_URA - 0.05)
fin_cut = rough_left - stock                       # viimeistelyveton poistama (säteellä)
print(f"viimeistely poistaa enintään {fin_cut[part | ura].max():.2f} mm "
      f"(urassa {fin_cut[ura].max():.2f}; tavoite noin vara {a.vara:g})")
print(f"kauluksen alapinnan pyöristys (pallo R{R:.3f}) vs. pitimen istukka: "
      f"{'OK' if interf <= 0 else f'ylitys {interf * 1000:.0f} um -> avarra pitimen reikää / upota istukkaa'}")

# ---- esikatselu ----
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(14, 9), gridspec_kw={"height_ratios": [3, 2]})
ax[0].fill_between(XG, 0, stock0, color="#dddddd", label="aihio nyt")
ax[0].fill_between(XG, 0, stock, color="#b8c4cc", label="valmis (pallon jälki)")
ax[0].plot(XG, TGT.clip(max=BIG), "k-", lw=0.8, label="profiili")
for name, seg, _ in passes:
    s_ = np.array(seg)
    ax[0].plot(s_[:, 0], s_[:, 1] - R, lw=0.4, color="#c25a00" if name != "viimeistely" else "#2f6fa8")
ax[0].set_xlim(X_TIP - S_URA - 4, 2.5); ax[0].set_ylim(0, a.vanha_d / 2 + 0.5)
ax[0].set_aspect("equal"); ax[0].grid(alpha=0.3); ax[0].legend(loc="upper left", fontsize=8)
ax[0].set_xlabel("X (G54)"); ax[0].set_ylabel("säde")
ax[0].set_title(f"Kytkinproben kärki: {n_r} rouhintaa (ap {a.ap:g}/{a.ap_ohut:g}) + viimeistely, noin {t_min / 60:.1f} h, "
                f"akseli Z {AX:.2f}")
# kauluksen alue suurennettuna + pitimen istukka
zoom = (s_grid > L - 1.5) & (s_grid < S_TOP + 0.5)
ax[1].plot(s_grid[zoom], TGT[zoom], "k-", lw=1, label="profiili")
ax[1].plot(s_grid[zoom], stock[zoom], "-", color="#2f6fa8", lw=1.2, label="valmis")
ss = np.linspace(L - 1.5, L, 100)
ax[1].plot(ss, np.maximum(1.8, (K.D_KAULUS / 2 - K.VIISTE) - (L - ss)), "--", color="#c25a00",
           label="pitimen istukka (90-kartio, reikä O3,6)")
ax[1].set_aspect("equal"); ax[1].grid(alpha=0.3); ax[1].legend(fontsize=8)
ax[1].set_xlabel("s = etäisyys kärjestä"); ax[1].set_ylabel("säde")
ax[1].set_title("kaulus ja varren juuri")
plt.tight_layout(); plt.savefig(a.out + ".png", dpi=110); print(a.out + ".png")
