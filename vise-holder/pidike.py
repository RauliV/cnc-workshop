# Ruuvipenkin pidike 3x20-latalle (alu-linssi): alatuki + 2 pehmikettä + X-stoppari.
# usage: python3 pidike.py [hampaiden alareuna pohjasta] [hampaiden korkeus] [leuan leveys] [latan mitattu leveys]
# Tuottaa: pidike_tuki.stl, pidike_pehmike.stl (2 kpl), pidike_leikkaus.png, pidike_sivu.png
# v3 (8.11.): sama + --kiila -> pidike_tuki_v3.stl, pidike_pehmike_v3.stl (kiristys painaa tuen pohjaan)
# v2 (8.11.): python3 pidike.py 19.0 2.7 68 20 --ote 2.0 --kulma 2.4 --tuen-pinta 19.4 --tuki -> pidike_tuki_v2.stl, pidike_pehmike_v2.stl, *_v2.png
#
# Poikkileikkaus (Y-Z, ruuvipenkin pohja Z=0, Y=0 latan keskilinja):
#   Tuki seisoo pohjalla. Sen yläpinta = hampaiden alareuna (+ FACE_ALLOW, tasataan koneella).
#   Pehmikkeet liukuvat X-suunnassa tuen alareunan koukkuuraan ja nojaavat tuen kylkeen.
#   Vapaana pehmikkeiden sisäpinnat ovat INT verran latan reunan sisäpuolella: latta painuu
#   väliin pienellä esijännityksellä, ja leuat puristavat pehmikkeitä hampaiden korkeudelta.
#   Tuen X+-päässä on stoppari, jota vasten latta asettuu. Stopparin edessä on ura,
#   jotta tasausjyrsintä ei tarvitse ajaa stopparin juureen asti.
import sys, struct, math
from PIL import Image, ImageDraw, ImageFont
# Valinnaiset (8.11., v2-pehmike tasatulle tuelle): --ote mm (nokan korkeus tuen pinnasta = latan reunan
# puristuskorkeus, yläpinta tasainen samalla korkeudella), --latta-yli mm (latan yläpinta nykyisen v1-pehmikkeen
# yläpinnan yläpuolella, mitattu; tästä lasketaan tasatun tuen korkeus), --kulma mm (päätykulmien paksuus X:ssä, 0 = ei), --leuka mm (kulma myös leuan päädyn yli ulospäin, 0 = ei)
def _opt(name, default):
    if name in sys.argv:
        i = sys.argv.index(name); v = float(sys.argv[i + 1]); del sys.argv[i:i + 2]; return v
    return default
GRIP = _opt("--ote", 0.0)
ABOVE_V1 = _opt("--latta-yli", 0.75)   # arvio: ennen tasausta noin 1,5, tasaus laski lattaa keskeltä 0,75
LIP_T = _opt("--kulma", 0.0)
JAW_LIP = _opt("--leuka", 0.0)
ZS_SET = _opt("--tuen-pinta", 0.0)
FACE_V2 = _opt("--tasausvara", 0.2)    # v2-tuki: pinta tulostetaan näin paljon korkeammaksi, jyrsitään ZS:ään     # v2: tuen yläpinta ruuvipenkin pohjasta (ohittaa --latta-yli-arvion)
TUKI_V2 = "--tuki" in sys.argv
if TUKI_V2: sys.argv.remove("--tuki")
# v3 (--kiila): tuen leveä jalka ja kyljen viiste KIILA_A astetta vaakatasosta; pehmikkeen sisäreuna nojaa viisteeseen
# ylhäältä. Leukojen kiristys painaa tuen ruuvipenkin pohjaan ja keskittää sen Y:ssä. Ei koukkua eikä uraa.
KIILA = "--kiila" in sys.argv
if KIILA: sys.argv.remove("--kiila"); TUKI_V2 = True
KIILA_A = _opt("--kiila-kulma", 60.0)
KIILA_YB, KIILA_Z1, KIILA_C = 11.9, 2.0, 0.2   # jalan reuna, viisteen alku, pehmikkeen pystyosan väli jalkaan
FONT = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)

H_TB = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0   # pohja -> hampaiden alareuna (MITTAA)
H_T  = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0    # hampaiden korkeus (MITTAA)
L    = float(sys.argv[3]) if len(sys.argv) > 3 else 60.0   # leuan leveys = pidikkeen pituus (MITTAA)
LATTA_W = float(sys.argv[4]) if len(sys.argv) > 4 else 20.0
LATTA_T = 3.0

INT = 0.10          # esijännitys per puoli: pehmikkeen vapaa sisäpinta latan reunan sisäpuolella
PAD_T = 5.0         # pehmikkeen paksuus latan reunasta leukaan
NOSE_H = 2.25       # puristuskorkeus tuen yläpinnasta
NOSE_W = 2.5        # nokan leveys ennen korkeaa osaa
LEAD = 0.4          # nokan sisäyläreunan viiste: latan voi painaa ylhäältä väliin
RISER_GAP = 0.2     # tuen kylki on näin paljon pehmikkeen sisäpinnan sisäpuolella (ei kosketa)
CHAMF = 1.0         # tuen yläreunan viiste: tasauksen jälkeen tasainen osa ±(riser - CHAMF + FACE_ALLOW)
FACE_ALLOW = 0.5    # tuki tulostetaan näin paljon korkeammaksi ja tasataan paikallaan
ATT = 6.0           # korkeus, jolla tuen kylki tukee pehmikettä (pehmikkeen juuri)
C = 0.15            # liukuvälys koukkuurassa (ei kantavassa ulkopinnassa)
CZ = 0.5           # pystyvälys koukun ja jalan yllä: nouseva liikkuva leuka ei saa nostaa tukea
FOOT_H, HOOK_Y0, HOOK_Y1, HOOK_H = 1.6, 6.0, 7.5, 4.0   # koukun jalka ja nousu (Y-mitat keskilinjasta)
STOP_LEN, STOP_H = 4.0, 2.0       # stopparin pituus X:ssä ja korkeus tuen yläpinnasta
GROOVE_LEN, GROOVE_D = 2.0, 0.5   # ura stopparin edessä: pituus ja syvyys tuen yläpinnasta

# linssin rata (linssi_alu.py): ohennus X +-AX, Y +-AY; ääriviivan terän reuna Y +-OY
TR = 3.175 / 2
RC, LW, LH = 20.0, 30.0, 12.0
SW = RC * math.asin(LW / 2 / RC)
AX, AY = SW + 2 * TR + 0.3, LH / 2 + 2 * TR + 0.3
OY = LH / 2 + TR
STOP_GAP = math.ceil((AX + 1.5) * 2) / 2   # linssin keskeltä stopparin pintaan, pyöristetty 0,5:een

yi = LATTA_W / 2 - INT            # pehmikkeen sisäpinta vapaana
yo = LATTA_W / 2 + PAD_T          # ulkopinta latta paikallaan
yr = yi - RISER_GAP               # tuen kylki
TOP = H_TB + H_T                  # pehmikkeen korkean osan yläpinta = hampaiden yläreuna
zn = H_TB + NOSE_H
ZS = None
if GRIP:                          # v2: tuen pinta nyt = v1-yläpinta + latta-yli - latan paksuus
    ZS = ZS_SET or (TOP + ABOVE_V1 - LATTA_T)
    zn = TOP = ZS + GRIP
# Päätykulmat: levy pehmikkeen kummassakin päässä tuen päädyn edessä (LIP_C väli), Y LIP_IN..yo, korkeus LIP_H.
# Lukitsee tuen ja pehmikkeet X-suunnassa toisiinsa. Kokoonpano: pehmikkeet leukoihin, tuki pudotetaan väliin
# ylhäältä (koukku menee tuen uraan alhaalta, ei liu'uteta). LIP_H jää latan alapinnan alle (latta jatkuu X-:ssa).
LIP_C, LIP_IN, LIP_H = 0.2, 2.0, H_TB - 2.0
XS = min(L - STOP_LEN, L / 2 + STOP_GAP)   # stopparin pinta: linssi leukojen keskelle, jos mahtuu
XC = XS - STOP_GAP                # linssin keskikohta (G58 X0)
assert H_TB - GROOVE_D - CHAMF > ATT, f"hampaiden alareuna {H_TB} on liian matalalla tälle profiilille"
assert yi + NOSE_W < yo and HOOK_Y1 + C < yr

# Tuki v2 (8.11.): tulostetaan valmiiksi mittaan pohja alaspäin ilman tukimateriaalia. Koukkuuran katto on
# 45°-viiste, kylki yi korkeudelta ATT2 asti (pehmikkeen nojaus), siitä ylöspäin yr. Sama v1/v2-pehmike sopii.
# Korkeudet 0,2 mm:n kerroksen monikertoja (--tuen-pinta 19.4: pinta 19.6, ura 18.8, stoppari 21.4).
ZA2, ATT2, CHAMF2, GROOVE_D2 = 4.5, 10.0, 0.6, 0.6
def base_profile_v2(ht):
    y0 = HOOK_Y0 - C
    R = [(y0, 0), (y0, ZA2), (yi, ZA2 + (yi - y0)), (yi, ATT2), (yr, ATT2), (yr, ht - CHAMF2), (yr - CHAMF2, ht)]
    return R + [(-y, z) for y, z in reversed(R)]

def kiila_top():
    return KIILA_Z1 + (KIILA_YB - yr) * math.tan(math.radians(KIILA_A))
def base_profile_v3(ht):
    R = [(KIILA_YB, 0), (KIILA_YB, KIILA_Z1), (yr, kiila_top()), (yr, ht - CHAMF2), (yr - CHAMF2, ht)]
    return R + [(-y, z) for y, z in reversed(R)]

def pad_profile_v3():
    t = math.tan(math.radians(KIILA_A))
    zw = KIILA_Z1 + (KIILA_YB - yi) * t          # viistelinja pehmikkeen sisäpinnan kohdalla
    return [(KIILA_YB + KIILA_C, 0), (yo, 0), (yo, TOP), (yi + LEAD, TOP), (yi, TOP - LEAD), (yi, zw),
            (KIILA_YB + KIILA_C, KIILA_Z1 - KIILA_C * t)]

def base_profile(ht):
    R = [(HOOK_Y0 - C, 0), (HOOK_Y0 - C, HOOK_H + CZ), (HOOK_Y1, HOOK_H + CZ), (HOOK_Y1, FOOT_H + CZ),
         (yi, FOOT_H + CZ), (yi, ATT), (yr, ATT), (yr, ht - CHAMF), (yr - CHAMF, ht)]
    return R + [(-y, z) for y, z in reversed(R)]

pad_profile = [(HOOK_Y0, 0), (yo, 0), (yo, TOP), (yi + NOSE_W, TOP), (yi + NOSE_W, zn), (yi + LEAD, zn), (yi, zn - LEAD),
               (yi, FOOT_H), (HOOK_Y1, FOOT_H), (HOOK_Y1, HOOK_H), (HOOK_Y0, HOOK_H)]
if TOP - zn < 1e-6:               # tasainen yläpinta: nokan porras pois
    pad_profile = [p for p in pad_profile if p[0] != yi + NOSE_W]

def area(P): return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) / 2

def earclip(P):
    idx, out = list(range(len(P))), []
    def inside(p, a, b, c):
        d = lambda u, v, w: (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
        return d(a, b, p) >= 0 and d(b, c, p) >= 0 and d(c, a, p) >= 0
    while len(idx) > 3:
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = P[i0], P[i1], P[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12: continue
            if any(inside(P[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            out.append((i0, i1, i2)); idx.pop(k); break
        else: raise RuntimeError("kolmiointi epäonnistui")
    out.append(tuple(idx)); return out

def prism(P, x0, x1):
    """Y-Z-profiili (vastapäivään) puristettuna X-suunnassa x0..x1, ulospäin osoittavat normaalit."""
    assert area(P) > 0
    a = [(x0, y, z) for y, z in P]; b = [(x1, y, z) for y, z in P]; t = []
    for i, j, k in earclip(P):
        t.append((a[i], a[k], a[j])); t.append((b[i], b[j], b[k]))
    n = len(P)
    for i in range(n):
        j = (i + 1) % n
        t.append((a[i], a[j], b[j])); t.append((a[i], b[j], b[i]))
    return t

def write_stl(path, tris):
    with open(path, "wb") as f:
        f.write(b"pidike".ljust(80, b" ")); f.write(struct.pack("<I", len(tris)))
        for p, q, r in tris:
            u = [q[k] - p[k] for k in range(3)]; v = [r[k] - p[k] for k in range(3)]
            nx, ny, nz = u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]
            m = math.sqrt(nx*nx + ny*ny + nz*nz) or 1
            f.write(struct.pack("<12fH", nx/m, ny/m, nz/m, *p, *q, *r, 0))

hb = H_TB + FACE_ALLOW
EPS = 0.02   # osat limittyvät hieman; viipalointiohjelma yhdistää ne
tuki = (prism(base_profile(hb), 0, XS - GROOVE_LEN + EPS)
        + prism(base_profile(H_TB - GROOVE_D), XS - GROOVE_LEN, XS + EPS)
        + prism(base_profile(H_TB + STOP_H), XS, L))
if not (GRIP or LIP_T):   # tuki on jo tulostettu ja tasattu: v2-ajo ei kirjoita sitä
    write_stl("pidike_tuki.stl", tuki)
if TUKI_V2:
    assert ZS is not None, "--tuki vaatii --ote (ja mieluiten --tuen-pinta)"
    TS = LATTA_T - 1.0            # stoppari 1 mm latan pinnan alle
    bp = base_profile_v3 if KIILA else base_profile_v2
    tuki2 = (prism(bp(ZS + FACE_V2), 0, XS - GROOVE_LEN + EPS)
             + prism(bp(ZS - GROOVE_D2), XS - GROOVE_LEN, XS + EPS)
             + prism(bp(ZS + TS), XS, L))
    TOUT = "pidike_tuki_v3.stl" if KIILA else "pidike_tuki_v2.stl"
    write_stl(TOUT, tuki2)
    if KIILA:
        print(f"kiila {KIILA_A:g}°: jalka ±{KIILA_YB:g}, viiste Z {KIILA_Z1:g}…{kiila_top():.2f}, painaa alas"
              f" {1 / math.tan(math.radians(KIILA_A)):.2f} x leuan voima (ilman kitkaa)")
    print(f"tuki -> {TOUT}: pinta {ZS + FACE_V2:.2f} (tasausvara {FACE_V2:g} -> {ZS:.2f}), ura {ZS - GROOVE_D2:.2f}, stoppari {ZS + TS:.2f}"
          f" (X {XS:g}…{L:g}), tasainen osa ±{yr - CHAMF2:.2f}, pohja ±{KIILA_YB if KIILA else HOOK_Y0 - C:.2f}")
if KIILA:
    pad_profile = pad_profile_v3()
if LIP_T > 0:
    yl = yo + JAW_LIP
    end_profile = [(LIP_IN, 0), (yl, 0), (yl, TOP)] + [p for p in pad_profile[3:7] if p != (yl, TOP)] \
                  + [(yi, LIP_H), (LIP_IN, LIP_H)]
    if KIILA:
        end_profile = [(LIP_IN, 0), (yl, 0), (yl, TOP), (yi + LEAD, TOP), (yi, TOP - LEAD), (yi, LIP_H), (LIP_IN, LIP_H)]
    a, b = -LIP_C - LIP_T, L + LIP_C + LIP_T
    pad = prism(end_profile, a, a + LIP_T) + prism(pad_profile, a + LIP_T - EPS, b - LIP_T + EPS) + prism(end_profile, b - LIP_T, b)
else:
    pad = prism(pad_profile, 0, L)
PAD_OUT = "pidike_pehmike_v3.stl" if KIILA else "pidike_pehmike_v2.stl" if (GRIP or LIP_T) else "pidike_pehmike.stl"
write_stl(PAD_OUT, pad)

# --- poikkileikkaus ---
W, H = 900, 520
S = min(24, (H - 130) / (TOP + 2), (W - 40) / (2 * (yo + 3)))
img = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(img)
cx, base = W // 2, H - 40
P = lambda y, z: (cx + y * S, base - z * S)
poly = lambda pts, fill: d.polygon([P(y, z) for y, z in pts], fill=fill, outline="black")
d.line([P(-19, 0), P(19, 0)], fill="gray", width=2)
for s in (1, -1):
    yj = yo + INT
    d.polygon([P(s * yj, 0), P(s * (yj + 2.5), 0), P(s * (yj + 2.5), TOP + 1), P(s * yj, TOP + 1)], fill="#aaaaaa")
    for k in range(int(H_T)):
        z = H_TB + k + 0.5; d.line([P(s * yj, z), P(s * (yj + 0.7), z + 0.5)], fill="black")
    pp = [(y + (LATTA_W / 2 - yi), z) for y, z in pad_profile]       # latta paikallaan: pehmike siirtynyt INT
    poly([(s * y, z) for y, z in (pp if s > 0 else pp[::-1])], "#3a7bd5")
poly((base_profile_v3 if KIILA else base_profile_v2)(ZS + FACE_V2) if TUKI_V2 else base_profile(hb), "#e8c46a")
d.line([P(-yr, H_TB), P(yr, H_TB)], fill="red", width=1)
ZL = ZS if ZS is not None else H_TB   # latan alapinta: v2:ssa tasatun tuen arvioitu pinta
if ZS is not None:
    d.line([P(-yr, ZS), P(yr, ZS)], fill="red", width=2)
poly([(-LATTA_W/2, ZL), (LATTA_W/2, ZL), (LATTA_W/2, ZL + LATTA_T), (-LATTA_W/2, ZL + LATTA_T)], "#cfd8dc")
zf = ZL + 0.8
d.rectangle([P(-AY, ZL + LATTA_T), P(AY, zf)], outline="green", width=2)
for s in (1, -1): d.line([P(s * OY, H_TB - 0.1), P(s * OY, zf)], fill="purple", width=2)
info = [f"Hampaiden alareuna {H_TB:g}, hampaat {H_T:g}, pituus {L:g}, latta {LATTA_W:g}. Punainen = tasaustaso {H_TB:g}",
        f"Tuki {2*yi:.2f} leveä alhaalta, kylki {2*yr:.2f}, tulostuskorkeus {hb:g}. Pehmike {PAD_T:g}, korkea osa {TOP:g}",
        f"Ohennus (vihreä) Y ±{AY:.2f}: rako pehmikkeeseen {LATTA_W/2 - AY:.2f}, korkeaan osaan {LATTA_W/2 + NOSE_W - AY:.2f}",
        f"Tasaus: terän keskipiste enintään Y ±{yi - 0.2 - TR:.2f} (reuna {yi - 0.2:.2f}), tasainen osa ±{yr - CHAMF + FACE_ALLOW:.2f}"]
if TUKI_V2:
    info = [f"{'v3 kiila ' + format(KIILA_A, 'g') + '°' if KIILA else 'v2'}: tuki {ZS + FACE_V2:g} -> tasaus {ZS:g}, ura {ZS - GROOVE_D2:g}, stoppari {ZS + LATTA_T - 1:g}, " + (f"jalka ±{KIILA_YB:g}, viiste {KIILA_Z1:g}…{kiila_top():.2f}" if KIILA else f"viiste 45° ({ZA2:g}…{ZA2 + yi - HOOK_Y0 + C:.2f}), kylki yi {ATT2:g} asti"),
            f"Pehmike yläpinta {TOP:g} (ote {GRIP:g}, latta {LATTA_T - GRIP:g} yli), kulmat {LIP_T:g} mm X 0/{L:g} ulkopuolella, korkeus {LIP_H:g}",
            f"Latta {LATTA_W:g} x {LATTA_T:g}, pinta {ZS + LATTA_T:g}. Leuat {H_TB + H_T:g} korkeat (sileät, alareunassa lovi). Kaikki korkeudet 0,2 mm:n monikertoja"]
elif ZS is not None:
    info.append(f"v2: tuki tasattu {ZS:.2f} (arvio), ote {GRIP:g}, latta pehmikkeen yli {LATTA_T - GRIP:.2f}, päätykulmat {LIP_T:g} mm")
for i, t in enumerate(info): d.text((10, 10 + 16 * i), t, fill="black", font=FONT)
img.save("pidike_leikkaus_v3.png" if KIILA else "pidike_leikkaus_v2.png" if PAD_OUT.endswith("v2.stl") else "pidike_leikkaus.png")

# --- sivukuva (X-Z) ---
W2, H2 = 900, 300
S2 = min(12, (H2 - 90) / (TOP + 2), (W2 - 100) / (L + 6))
img = Image.new("RGB", (W2, H2), "white"); d = ImageDraw.Draw(img)
ox, base = 60, H2 - 40
Q = lambda x, z: (ox + x * S2, base - z * S2)
d.line([Q(-3, 0), Q(L + 3, 0)], fill="gray", width=2)
top = [(0, hb), (XS - GROOVE_LEN, hb), (XS - GROOVE_LEN, H_TB - GROOVE_D), (XS, H_TB - GROOVE_D),
       (XS, H_TB + STOP_H), (L, H_TB + STOP_H), (L, 0), (0, 0)]
d.polygon([Q(x, z) for x, z in top], fill="#e8c46a", outline="black")
d.line([Q(0, H_TB), Q(XS - GROOVE_LEN, H_TB)], fill="red")
d.rectangle([Q(-3, H_TB + LATTA_T), Q(XS, H_TB)], outline="black", fill=None)
d.rectangle([Q(XC - AX, H_TB + LATTA_T), Q(XC + AX, H_TB + 0.8)], outline="green", width=2)
d.line([Q(XC, H_TB - 1), Q(XC, H_TB + LATTA_T + 2)], fill="blue")
d.text((10, 10), f"Stoppari X {XS:g}, linssin keskikohta X {XC:.2f} (tuen X- päästä), ohennus {XC-AX:.2f}…{XC+AX:.2f}, rako stoppariin {XS-XC-AX:.2f}", fill="black", font=FONT)
d.text((10, 26), f"Ura {XS-GROOVE_LEN:g}…{XS:g}: tasauksen terän keskipiste enintään X {XS - TR - 0.3:.2f}", fill="black", font=FONT)
img.save("pidike_sivu_v3.png" if KIILA else "pidike_sivu_v2.png" if PAD_OUT.endswith("v2.stl") else "pidike_sivu.png")
if ZS is not None:
    print(f"tuen pinta arvio {ZS:.2f} (v1-yläpinta {H_TB + H_T:g} + latta-yli {ABOVE_V1:g} - {LATTA_T:g}),"
          f" ote {GRIP:g}, latta pehmikkeen yli {LATTA_T - GRIP:.2f}")
print(f"pehmike -> {PAD_OUT}: yläpinta {TOP:.2f}, nokka {zn:.2f}" + (f", kulmat {LIP_T} mm, pituus {L + 2 * (LIP_C + LIP_T):.1f}, kulman korkeus {LIP_H:.1f}" if LIP_T else ""))
print(f"tuki {len(tuki)} kolmiota, pehmike {PAD_T} x {TOP} x {L}; linssin keskikohta X {XC:.2f}; rako ohennus->pehmike {LATTA_W/2-AY:.3f}")
