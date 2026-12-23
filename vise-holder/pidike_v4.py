#!/usr/bin/env python3
# Pidike v4 (8.11.2026): v1:n rakenne (pehmikkeiden koukku tuen alareunan uraan, tuki ja pehmikkeet pohjalla
# samassa tasossa) seuraavin muutoksin:
#  - korkeudet kuten v2: tuen pinta tulostetaan ZS + tasausvara ja tasataan ZS:ään, pehmikkeet ja stoppari 1,0 mm
#    latan pinnan alla (yläpinta tasainen, ote 2,0 mm)
#  - kallistus kompensoidaan valmiiksi: tuen yläosa (pinta, ura, stoppari) kallistetaan mitattua kallistusta vastaan,
#    jolloin se on ruuvipenkissä koneen XY-tason suuntainen. Valinnaisesti myös pehmikkeiden yläpinta.
#  - tuki ei liu'u pehmikkeiden läpi: pehmikkeiden X+-päässä seinä, johon tuki pysähtyy (tuki liu'utetaan X−-päästä)
#  - koukun ulkopuolelle 0,25 mm väli (v1:ssä koukku oli kiinni uran seinässä eikä pehmike voinut joustaa 0,1 ulos)
#  - pehmikkeen pohjassa myös ulospäin kieleke leuan alareunan loveen (profiili T, ei L): pehmike ei nouse leuasta
#    eikä putoa leuan auetessa. Lovi noin 3,1 x 3,35 (7.11.), kielekkeen yläpinta ja pää 0,3 mm loven pinnoista.
#  - Y+-merkki: nasta tuen X−-päädyssä Y+-puolella pohjan tasalla (kallistuksen takia tuki ei ole symmetrinen)
#
#   python3 pidike_v4.py [--kallistus gx,gy] [--pehmike-kallistus] [--tuen-pinta 19.4] [--tasausvara 0.2]
# Kallistus: latan pinnan kaltevuus koneen kehyksessä (mm/mm), jonka ruuvipenkin pohja ja tuki aiheuttavat.
# Oletus 0.0044,-0.0057 = latan kallistus ennen tuen tasausta miinus tasauksen jälkeen (8.11.: X +0,30 -> +0,155 / 34,
# Y -0,14 -> -0,066 / 13), eli tasauksen poistama osa. Tuen X+ = stoppari = koneen X+, Y+-merkki koneen Y+-suuntaan.
import argparse, math, struct, os

ap = argparse.ArgumentParser()
ap.add_argument("--kallistus", default="0.0044,-0.0057")
ap.add_argument("--v7", action="store_true", help="v7 (10.11.): v6:n tuki ilman kattoa, alkuperäinen korokestoppari (XC + 22, ura edessä, 1 mm latan pinnan alla), pituus v5-pehmikkeiden pysäyttimeen (L + 2), urat auki, kallistus uuden paikan mittauksesta (oletus 0.0,0.0111 pidikkeen kehyksessä: 10.11. latta suoralla v6-tuella X +0,0001, Y -0,0111 koneen kehyksessä, pidike käännetty 180°), tasausvara 0,3. Vain tuki.")
ap.add_argument("--v6", action="store_true", help="v6 (10.11.): v5:n tuki suorana (ei kallistusta, ei Y+-nastaa) ja takaseinässä koukkuurat auki, jolloin tuki liukuu pehmikkeiden koukkuihin kummasta päästä tahansa. Vain tuki.")
ap.add_argument("--pehmike-kallistus", action="store_true", help="kallista myös pehmikkeiden yläpinta")
ap.add_argument("--tuen-pinta", type=float, default=19.4)
ap.add_argument("--tasausvara", type=float, default=0.2)
ap.add_argument("--ote", type=float, default=2.0)
ap.add_argument("--seina", type=float, default=2.0, help="leuan päätyjen yli menevien kielekkeiden paksuus X:ssä")
ap.add_argument("--seina-pituus", type=float, default=3.0, help="pehmikkeen stopparinpään sisäänpäin kasvatetun osan pituus X:ssä")
ap.add_argument("--seina-ulos", type=float, default=1.0, help="päätyosa ulottuu näin paljon kielekkeen pään yli ulospäin")
ap.add_argument("--leuka-pituus", type=float, default=69.8, help="leuan pituus X:ssä (9.11. mitattu: paria kymmenystä vaille 70; 7.11. arvo 68 oli väärä)")
ap.add_argument("--leuka-vali", type=float, default=0.3, help="X−-kielekkeen väli leuan päätyyn (kielekkeiden väli = leuka + väli)")
ap.add_argument("--leuka-vali-yplus", type=float, help="Y+-pehmikkeen oma väli (oletus sama kuin --leuka-vali); 8.11. sovitettu vain Y−")
ap.add_argument("--kansi", default="ei", choices=["molemmat", "Yminus", "Yplus", "ei"],
                help="leuan yläpuolen kansi (pehmike paikoittuu myös leuan päältä)")
ap.add_argument("--kansi-leveys", type=float, default=8.0, help="kansi leuan päällä leuan pinnasta ulospäin")
ap.add_argument("--kansi-paksuus", type=float, default=1.2, help="kannen harjan korkeus leuan yläpinnasta")
ap.add_argument("--leuka-yla", type=float, default=21.7, help="leuan yläpinta pohjasta")
ap.add_argument("--pohjarako", type=float, default=0.2, help="kannellisen pehmikkeen rako pohjaan (Z leuan päältä)")
ap.add_argument("--ilman-taskua", dest="tasku", action="store_false",
                help="ilman taskua: stoppari tukeen ja seinä X 65…68 (oletus 9.11. alkaen: tasku pehmikkeisiin, huulet latan reunojen päälle, takaseinä X 68)")
ap.add_argument("--tasku-paikka", default="pehmike", choices=["pehmike", "tuki"],
                help="tuki = v5: tasku tuen X+-päässä (takaseinä + katto latan pään yli), pehmikkeissä ei huulia; tiedostot pidike_v5_*")
ap.add_argument("--huuli", type=float, default=2.9, help="huulen ulottuma latan reunan päälle (nokasta sisäänpäin)")
ap.add_argument("--huuli-vali", type=float, default=0.05, help="huulen alapinta latan pinnan yläpuolella")
ap.add_argument("--huuli-paksuus", type=float, default=1.2)
ap.add_argument("--taskun-pituus", type=float, default=3.0, help="huulen pituus X:ssä (takaseinästä)")
ap.add_argument("--tuen-ura", type=float, default=4.0, help="tasku: tuen pään ura (tasauksen pää, huulten alla)")
ap.add_argument("--lovi", default="3.1,3.35", help="leuan alareunan loven korkeus ja syvyys (mm)")
ap.add_argument("--kieleke-vali", type=float, default=0.3)
ap.add_argument("--leveys", type=float, default=20.0,
                help="latan leveys (mm, mieluiten mikrometrillä mitattu pienin arvo). Pehmikkeet ovat samat kaikille "
                     "leveyksille: ne siirtyvät leukojen mukana (W-20)/2 ulospäin, joten tuen koukkuurat ja siivet "
                     "siirretään saman verran. Muu kuin 20 tuottaa tiedostonimeen _<leveys>mm (8.12.2026).")
a = ap.parse_args()
if a.v7:
    a.tasku_paikka, a.pehmike_kallistus = "tuki", False
    if a.kallistus == "0.0044,-0.0057":
        a.kallistus = "0.0,0.0111"
    if a.tasausvara == 0.2:
        a.tasausvara = 0.3
if a.v6:
    a.kallistus, a.tasku_paikka, a.pehmike_kallistus = "0,0", "tuki", False
GX, GY = (float(v) for v in a.kallistus.split(","))
KH, KD = (float(v) for v in a.lovi.split(","))

T, W, L = 3.0, a.leveys, a.leuka_pituus
DW = (W - 20.0) / 2             # pehmikkeiden siirtymä ulospäin 20 mm:n latan asennosta
ZS, FA = a.tuen_pinta, a.tasausvara
TOP = ZS + a.ote                       # pehmikkeen yläpinta (tasainen)
STOP_TOP = ZS + T - 1.0                # stoppari 1 mm latan pinnan alle
# Tasausvara myös stopparin ja pehmikkeiden yläpinnoissa: kaikki tasataan samalla ohjelmalla koneen tasoon
# (tuki ZS, stoppari ja pehmikkeet latan pinta - 1). Tuen voi siksi tulostaa ylösalaisin: tuet yläpintaan, jäljet tasataan.
TOPP, STOPP = TOP + FA, STOP_TOP + FA
INT, PAD_T, LEAD, RISER_GAP, CHAMF = 0.10, 5.0, 0.4, 0.2, 0.6
ATT, C, CZ = 6.0, 0.15, 0.5
FOOT_H, HOOK_Y0, HOOK_Y1, HOOK_H = 1.6, 6.0 + DW, 7.5 + DW, 4.0
HOOK_OUT = 0.25                        # koukun ulkopuolen väli uran seinään
STOP_GAP, XC = 22.0, L / 2              # linssin keskikohta leuan keskellä (69,8 -> X 34,9), stoppari (ilman taskua) XC + 22
XS = XC + STOP_GAP
GROOVE_LEN, GROOVE_D = 2.0, 0.6
LIP_IN = 2.0 + DW
yi, yo = W / 2 - INT, W / 2 + PAD_T
yr = yi - RISER_GAP


def tuki_profile(ht):
    y0 = HOOK_Y0 - C
    R = [(y0, 0), (y0, HOOK_H + CZ), (HOOK_Y1 + HOOK_OUT, HOOK_H + CZ), (HOOK_Y1 + HOOK_OUT, FOOT_H + CZ),
         (yi, FOOT_H + CZ), (yi, ATT), (yr, ATT), (yr, ht - CHAMF), (yr - CHAMF, ht)]
    return R + [(-y, z) for y, z in reversed(R)]


TH, TO = KH - a.kieleke_vali, yo + KD - a.kieleke_vali     # kielekkeen yläpinta ja ulkopää
# Stopparinpää: pehmikkeen profiili kasvaa leuan kohdalla viimeisen SW:n matkalla sisäänpäin Y LIP_IN:iin asti
# (umpinainen pohjasta yläpintaan), jolloin tuki pysähtyy seinään. Tuki on SW lyhyempi kuin leuka.
# Leuan päätyjen yli kummassakin päässä pieni ZY-tason kieleke ulkosivulla (Y yi+0,1…WO): pehmike lukittuu leukaan X:ssä.
SW = a.seina_pituus
LT = L - SW                            # tuen pituus
WO = TO + a.seina_ulos
JT = a.leuka_yla


V5 = a.tasku_paikka == "tuki"
TASKU = a.tasku and not V5
LZ0 = ZS + T + a.huuli_vali             # huulen alapinta
LZ1 = LZ0 + a.huuli_paksuus             # huulen ja takaseinän yläpinta
YL = yi - a.huuli                       # huulen sisäreuna
PL, TG = a.taskun_pituus, a.tuen_ura
if TASKU or V5:
    LT = L                              # tuki koko leuan mittainen, latta pysähtyy takaseinään X 68
BW = 2.0                                # v5: tuen takaseinän paksuus X 68…70
RT = LZ0 + 3.0 + 1.0                    # v5: katon yläpinta (alapinta nousee 45° X 68 -> 65)
RY = yi - 0.5                           # v5: katon leveys ±, pehmikkeen nokan sisäpuolella


def profiles(cap, lip=None):
    """Pehmikkeen profiili ja stopparinpään seinän profiili. Kansi: leuan yläpuolelle kaartuva kansi, jonka alapinta
    nojaa leuan yläpintaan (Z-paikoitus leuasta, pohjaan rako). Yläpinta latan puolelta: ensin jyrkkä nousu, pyöristyvä
    harja ja loivasti leuan päälle häipyvä kärki (kosini)."""
    bg = a.pohjarako if cap else 0.0
    up = [(TO, bg), (TO, TH), (yo, TH)]
    if cap:
        RL, CW, CT, TIP = 0.4, a.kansi_leveys, a.kansi_paksuus, 0.6
        cy, cz = yo + 0.8, JT + CT            # harja
        sy = yo - 1.0                         # nousu alkaa pehmikkeen yläpinnasta
        up += [(yo, JT - RL), (yo + RL, JT), (yo + CW, JT), (yo + CW, JT + TIP)]
        n = 12
        for k in range(1, n):                 # loiva osa: kärjestä harjalle
            t = k / n
            up.append((yo + CW + (cy - yo - CW) * t, JT + TIP + (CT - TIP) * (0.5 - 0.5 * math.cos(math.pi * t))))
        up.append((cy, cz))
        for k in range(1, 10):                # jyrkkä osa: harjalta alas pehmikkeen yläpintaan (neljännesellipsi)
            th = math.radians(90 * k / 10)
            up.append((cy - (cy - sy) * math.sin(th), TOPP + (cz - TOPP) * math.cos(th)))
        up.append((sy, TOPP))
    else:
        up.append((yo, TOPP))
    if lip:                                   # taskun kohta: huuli latan reunan päälle
        yl, z0, z1 = lip
        inner = [(up[-1][0], z1), (yl, z1), (yl, z0), (yi, z0)]
    else:
        inner = [(yi + LEAD, TOPP), (yi, TOPP - LEAD)]
    pad = [(HOOK_Y0, bg)] + up + inner + [(yi, FOOT_H + bg), (HOOK_Y1, FOOT_H + bg),
                                          (HOOK_Y1, HOOK_H + bg), (HOOK_Y0, HOOK_H + bg)]
    wall = [(LIP_IN, bg)] + up + [(LIP_IN, TOPP)]
    return pad, wall, bg


CAP_M = a.kansi in ("molemmat", "Yminus")
CAP_P = a.kansi in ("molemmat", "Yplus")
pad_profile, wall_profile, _ = profiles(CAP_M)        # piirroksiin (Y−)


def area(P):
    return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) / 2


def earclip(P):
    idx, out = list(range(len(P))), []
    def inside(p, a, b, c):
        d = lambda u, v, w: (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
        return d(a, b, p) >= 0 and d(b, c, p) >= 0 and d(c, a, p) >= 0
    while len(idx) > 3:
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            A, B, Cc = P[i0], P[i1], P[i2]
            if (B[0] - A[0]) * (Cc[1] - A[1]) - (B[1] - A[1]) * (Cc[0] - A[0]) <= 1e-12:
                continue
            if any(inside(P[j], A, B, Cc) for j in idx if j not in (i0, i1, i2)):
                continue
            out.append((i0, i1, i2)); idx.pop(k); break
        else:
            raise RuntimeError("kolmiointi epäonnistui")
    out.append(tuple(idx)); return out


def prism(P, x0, x1):
    assert area(P) > 0
    A = [(x0, y, z) for y, z in P]; B = [(x1, y, z) for y, z in P]; t = []
    for i, j, k in earclip(P):
        t.append((A[i], A[k], A[j])); t.append((B[i], B[j], B[k]))
    for i in range(len(P)):
        j = (i + 1) % len(P)
        t.append((A[i], A[j], B[j])); t.append((A[i], B[j], B[i]))
    return t


def box(x0, x1, y0, y1, z0, z1):
    return prism([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1)


def tilt(tris, zmin):
    """Kompensoi kallistus: pisteet z > zmin lasketaan GX, GY:n mukaan (X linssin keskikohdasta)."""
    f = lambda p: (p[0], p[1], p[2] - (GX * (p[0] - XC) + GY * p[1])) if p[2] > zmin else p
    return [tuple(f(p) for p in t) for t in tris]


def mirror_y(tris):
    return [tuple((p[0], -p[1], p[2]) for p in (t[0], t[2], t[1])) for t in tris]


def write_stl(path, tris):
    with open(path, "wb") as fh:
        fh.write(b"pidike v4".ljust(80, b" ")); fh.write(struct.pack("<I", len(tris)))
        for p, q, r in tris:
            u = [q[k] - p[k] for k in range(3)]; v = [r[k] - p[k] for k in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            m = math.sqrt(sum(c * c for c in n)) or 1
            fh.write(struct.pack("<12fH", *(c / m for c in n), *p, *q, *r, 0))


EPS = 0.02
ht = ZS + FA
def prism_y(Pxz, y0, y1):
    """XZ-profiili puristettuna Y-suunnassa (vastapäivään x oikealle, z ylös)."""
    return [tuple((p[1], p[0], p[2]) for p in (t[0], t[2], t[1])) for t in prism(Pxz, y0, y1)]


if a.v7:    # korokestoppari tuessa, ei kattoa: pinta X 0…XS-2, ura XS-2…XS, stoppari XS…L+BW
    tuki = (prism(tuki_profile(ht), 0, XS - GROOVE_LEN + EPS)
            + prism(tuki_profile(ht - FA - GROOVE_D), XS - GROOVE_LEN, XS + EPS)
            + prism(tuki_profile(STOPP), XS, L + BW))
elif V5:      # tasku tuessa: pinta X 0…L−TG, ura katon alla, takaseinä X L…L+BW, katto latan pään päällä
    tuki = (prism(tuki_profile(ht), 0, L - TG + EPS) + prism(tuki_profile(ht - FA - GROOVE_D), L - TG, L + EPS)
            + (prism(tuki_profile(RT), L, L + BW) if a.v6 else box(L, L + BW, -yr, yr, 0.0, RT))   # v6: urat auki
            + prism_y([(L + EPS, LZ0), (L + EPS, RT), (L - 3.0, RT), (L - 3.0, LZ0 + 3.0)], -RY, RY))
elif TASKU:   # ei stopparia: pinta X 0…L−TG, ura huulten alla ja takaseinän edessä (tasaus päättyy uraan)
    tuki = (prism(tuki_profile(ht), 0, L - TG + EPS) + prism(tuki_profile(ht - FA - GROOVE_D), L - TG, L))
else:
    tuki = (prism(tuki_profile(ht), 0, XS - GROOVE_LEN + EPS)
            + prism(tuki_profile(ht - FA - GROOVE_D), XS - GROOVE_LEN, XS + EPS)
            + prism(tuki_profile(STOPP), XS, LT))
tuki = tilt(tuki, ATT + 1.0)
if not a.v6:
    tuki += box(-1.0, EPS, 2.5, 4.5, 0.0, 2.0)        # Y+-merkki X−-päädyssä (v6 on symmetrinen, ei merkkiä)
# X−-pään kieleke ZY-tasossa: vain ulkosivulla (Y yi+0,1…WO), jotta tuki mahtuu sisään X−-päästä. Leuan kohdalla
# (Y >= yo) se on leuan-välin päässä leuan päädystä; pehmike istuu leuan päälle kahden päätyosan väliin ja lukittuu X:ssä.
def make_pad(gap, cap):
    pp, ww, bg = profiles(cap)
    xk = [(yi + 0.1, bg), (yo + EPS, bg), (yo + EPS, TOPP), (yi + 0.1, TOPP)]
    xk_out = [(yo, bg), (WO, bg), (WO, TOPP), (yo, TOPP)]
    xminus = prism(xk, -a.seina, EPS) + prism(xk_out, -a.seina, -gap)          # X−-kieleke, väli leuan päätyyn
    if V5:      # ei huulia: runko leuan mittainen, X+-kieleke leuan päätyä vasten ja sen takana tuen pysäytin
        stop = [(LIP_IN, bg), (WO, bg), (WO, TOPP), (LIP_IN, TOPP)]
        return (prism(pp, 0, L + EPS) + xminus + prism(xk, L, L + BW + EPS) + prism(xk_out, L, L + BW + EPS)
                + prism(stop, L + BW, L + BW + a.seina))
    if TASKU:
        p_in, _, _ = profiles(cap, (YL + 0.5, LZ0 + 0.4, LZ1))               # sisääntulo: huuli korkeammalla
        p_lip, _, _ = profiles(cap, (YL, LZ0, LZ1))
        bw = [(LIP_IN, bg), (WO, bg), (WO, TOPP), (yo, TOPP), (yo, LZ1), (LIP_IN, LZ1)]   # takaseinä
        return (prism(pp, 0, L - PL + EPS) + prism(p_in, L - PL, L - PL + 0.8 + EPS) + prism(p_lip, L - PL + 0.8, L + EPS)
                + xminus + prism(bw, L, L + a.seina))
    return (prism(pp, 0, LT + EPS) + prism(ww, LT, L + EPS) + xminus
            + prism(xk, L, L + a.seina) + prism(xk_out, L, L + a.seina))        # X+-kieleke leuan päätyä vasten
GAP_P = a.leuka_vali if a.leuka_vali_yplus is None else a.leuka_vali_yplus
pad_p, pad_m = make_pad(GAP_P, CAP_P), mirror_y(make_pad(a.leuka_vali, CAP_M))
if a.pehmike_kallistus:
    pad_p, pad_m = tilt(pad_p, TOPP - LEAD - 0.01), tilt(pad_m, TOPP - LEAD - 0.01)
HERE = os.path.dirname(os.path.abspath(__file__))
PRE = "pidike_v7_" if a.v7 else "pidike_v6_" if a.v6 else "pidike_v5_" if V5 else "pidike_"
SUF = "" if W == 20.0 else f"_{W:g}mm"
OUTS = ([PRE + "tuki" + SUF + ".stl", PRE + "pehmike_Yplus" + SUF + ".stl", PRE + "pehmike_Yminus" + SUF + ".stl"] if V5 else
        ["pidike_tuki_v4" + SUF + ".stl", "pidike_pehmike_v4_Yplus" + SUF + ".stl", "pidike_pehmike_v4_Yminus" + SUF + ".stl"])
for fn, tr in list(zip(OUTS, (tuki, pad_p, pad_m)))[:1 if (a.v6 or a.v7) else 3]:
    write_stl(os.path.join(HERE, fn), tr)

# yhteenveto: tuen pinnan korkeus kulmissa tulosteessa (ennen tasausta)
comp = lambda x, y: -(GX * (x - XC) + GY * y)
corners = {f"X{x:g} Y{y:+g}": ht + comp(x, y) for x in (0, XS - GROOVE_LEN) for y in (-yr + CHAMF, yr - CHAMF)}
print(f"Kallistus GX {GX:+.4f}, GY {GY:+.4f} mm/mm: tuen pinta tulosteessa {min(corners.values()):.3f}…"
      f"{max(corners.values()):.3f} (keskellä {ht:.2f}), tasataan {ZS:g}:aan")
print("  kulmat: " + "  ".join(f"{k} {v:.3f}" for k, v in corners.items()))
if not (TASKU or V5): print(f"Stoppari tulosteessa {STOPP:g} (kompensoituna {STOPP + comp(XS, 0):.3f} … {STOPP + comp(LT, 0):.3f}), tasataan {STOP_TOP:g}:aan, ura {ZS - GROOVE_D:g}")
print(f"Pehmikkeet tulosteessa {TOPP:g}, tasataan {TOP:g}:aan" + (f" kallistettuna ({TOP + comp(0, 12.5):.3f} … {TOP + comp(L, -12.5):.3f})" if a.pehmike_kallistus else " (tasainen)")
      + ("" if (TASKU or V5) else f", stopparinpään seinä X {LT:g}…{L:g} sisäänpäin Y ±{LIP_IN:g}:een, tuen pituus {LT:g}"))
print(f"Kielekkeet leuan päätyjen yli: X {-a.seina:g}…−väli ja {L:g}…{L + a.seina:g}{' (takaseinä)' if TASKU else ''}, Y {yi + 0.1:g}…{WO:g};"
      f" väli Y− {a.leuka_vali:g}, Y+ {GAP_P:g}")
print(f"Kansi leuan päällä: {a.kansi}" + (f" (alapinta {JT:g} leuan päällä Y {yo + 0.4:g}…{yo + a.kansi_leveys:g}, harja {JT + a.kansi_paksuus:g}"
      f" Y {yo + 0.8:g}, pohjarako {a.pohjarako:g})" if a.kansi != "ei" else ""))
if TASKU:
    print(f"Tasku: huulet X {L - PL:g}…{L:g} (sisääntulo 0,8 mm porrastettu), Y {YL:g}…{yi:g} latan reunan päällä,"
          f" alapinta {LZ0:.2f} (latta {ZS + T:g} + {a.huuli_vali:g}), yläpinta {LZ1:.2f}; takaseinä X {L:g}…{L + a.seina:g}"
          f" Y {LIP_IN:g}…{WO:g}; tuki {L:g} mm, ura X {L - TG:g}…{L:g}; latan pää X {L:g} = {L - XC:g} linssin keskeltä")
print(f"Pehmikkeen T-kieleke loveen: Y {yo:g}…{TO:g}, Z 0…{TH:g} (lovi {KH:g} x {KD:g}), pohja {TO - HOOK_Y0:.2f} leveä")
if a.v7:
    print(f"v7: korokestoppari X {XS:g}…{L + BW:g} (latan pää X {XS:g} = {STOP_GAP:g} linssin keskeltä, linssi X {XC:g}),"
          f" stoppari {STOPP:g} -> {STOP_TOP:g} kompensoituna {STOPP + comp(XS, 0):.3f} … {STOPP + comp(L + BW, 0):.3f},"
          f" ura X {XS - GROOVE_LEN:g}…{XS:g} pohja {ht - FA - GROOVE_D:.2f}, ei kattoa, urat auki")
if V5 and not a.v7:
    print(f"v5 tasku tuessa: takaseinä X {L:g}…{L + BW:g} Y ±{yr:g} Z 0…{RT:.2f}, katto X {L - 3:g}…{L:g} Y ±{RY:g},"
          f" alapinta {LZ0:.2f} (X {L:g}) -> {LZ0 + 3:.2f} (X {L - 3:g}) 45°, ura X {L - TG:g}…{L:g};"
          f" pehmikkeissä tuen pysäytin X {L + BW:g}…{L + BW + a.seina:g} Y {LIP_IN:g}…{WO:g}")
print("Kirjoitettu " + ", ".join(OUTS[:1] if (a.v6 or a.v7) else OUTS) + (" (pehmikkeet: v5)" if (a.v6 or a.v7) else ""))

# --- tarkistus ja esikatselu (pidike_v4.png) ---
from PIL import Image, ImageDraw, ImageFont, ImageChops
jaw = [(yo, KH), (yo, JT), (yo + 11, JT), (yo + 11, 0.0), (yo + KD, 0.0), (yo + KD, KH)][::-1]


def mask(P, dy=0.0, S=40):
    im = Image.new("L", (40 * S, 25 * S), 0)
    ImageDraw.Draw(im).polygon([(20 * S + (y + dy) * S, 24 * S - z * S) for y, z in P], fill=255)
    return im


def ov(Pa, Pb, dy=0.0):
    m = ImageChops.multiply(mask(Pa), mask(Pb, dy))
    return sum(1 for v in m.getdata() if v > 128) / 1600


tp = tuki_profile(ht)
print(f"Päällekkäisyys: tuki-pehmike vapaana {ov(tp, pad_profile):.3f} mm², pehmike 0,1 ulos {ov(tp, pad_profile, 0.1):.3f},"
      f" pehmike-leuka {ov(jaw, pad_profile):.3f} (kosketusviiva leuan pinnalla)")
F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
FB = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 16)
img = Image.new("RGB", (1700, 760), "white"); d = ImageDraw.Draw(img)
S = 17; cx, base = 450, 640
P = lambda y, z: (cx + y * S, base - z * S)
d.text((14, 10), "Pidike v4: v1:n koukkurakenne, T-profiilin pehmikkeet (kieleke leuan loveen), korkeudet kuten v2, kallistus kompensoitu, "
       "tuki pysähtyy pehmikkeiden stopparinpään seinään", fill="black", font=FB)
d.text((14, 34), f"Poikkileikkaus linssin keskeltä (X 34). Kallistus GX {GX:+.4f}, GY {GY:+.4f} mm/mm. Mitat mm, ruuvipenkin pohja Z 0.",
       fill="black", font=F)
d.line([P(-21, 0), P(21, 0)], fill="gray", width=2)
jaw_draw = [(yo, KH), (yo, JT), (yo + 9, JT), (yo + 9, 0.0), (yo + KD, 0.0), (yo + KD, KH)]
for sg in (1, -1):
    d.polygon([P(sg * y, z) for y, z in jaw_draw], fill="#bbbbbb", outline="#888888")
tp_c = [(y, z - GY * y if z > ATT + 1 else z) for y, z in tp]
d.polygon([P(y, z) for y, z in tp_c], fill="#e8c46a", outline="black")
for sg in (1, -1):
    d.polygon([P(sg * y, z) for y, z in pad_profile], fill="#e0453a", outline="black")
d.line([P(-yr, ZS), P(yr, ZS)], fill="red", width=1)
d.polygon([P(-10, ZS), P(10, ZS), P(10, ZS + T), P(-10, ZS + T)], fill="#cfd8dc", outline="black")
lab = lambda y, z, t, dx=6, dy=-8: (d.ellipse([P(y, z)[0] - 3, P(y, z)[1] - 3, P(y, z)[0] + 3, P(y, z)[1] + 3], fill="black"),
                                    d.text((P(y, z)[0] + dx, P(y, z)[1] + dy), t, fill="black", font=F))
lab(TO, TH, f"kieleke Y {TO:g}, Z {TH:g}", dx=8, dy=-40)
lab(yo + KD, KH, f"lovi {KH:g} x {KD:g}", dx=8, dy=2)
lab(yo, TOPP, f"pehmike {TOPP:g} -> {TOP:g}", dx=8)
lab(-10, ZS + T, f"latta {ZS + T:g}", dx=-90, dy=-24)
lab(yr, ht, f"tuki {ht:g} -> {ZS:g}", dx=8, dy=-26)
lab(HOOK_Y1 + HOOK_OUT, FOOT_H + CZ, f"väli {HOOK_OUT:g}", dx=8, dy=2)
# sivukuva X-Z: korkeudet oikeassa mittakaavassa, kallistuksen kompensointi 10-kertaisena
S2 = 9.5; ox, b2 = 980, 300
Qz = lambda x, z: (ox + x * S2, b2 - (z - 12.0) * S2)
cmp10 = lambda x, z: z - 10 * GX * (x - XC)
d.text((ox - 20, 70), "Sivukuva X-Z keskilinjalla (kallistuksen kompensointi 10x suurennettuna)", fill="black", font=FB)
gz = ht - FA - GROOVE_D
top = ([(0, cmp10(0, ht)), (L - TG, cmp10(L - TG, ht)), (L - TG, cmp10(L - TG, gz)), (L, cmp10(L, gz))] if TASKU else
       [(0, cmp10(0, ht)), (XS - GROOVE_LEN, cmp10(XS - GROOVE_LEN, ht)), (XS - GROOVE_LEN, cmp10(XS - GROOVE_LEN, gz)),
        (XS, cmp10(XS, gz)), (XS, cmp10(XS, STOPP)), (LT, cmp10(LT, STOPP))])
d.polygon([Qz(x, z) for x, z in top] + [Qz(LT, 12.0), Qz(0, 12.0)], fill="#e8c46a", outline="black")
d.line([Qz(-6, ZS), Qz(L + 8, ZS)], fill="red", width=1)
d.text((Qz(L + 8, ZS)[0] + 4, Qz(L + 8, ZS)[1] - 8), f"tasaus {ZS:g}", fill="red", font=F)
d.text((Qz(0, ht)[0] + 10, Qz(0, ht)[1] - 46), "tulosteen muoto: tuen pinta X-:ssä korkeampi, X+:ssa matalampi.", fill="black", font=F)
d.text((Qz(0, ht)[0] + 10, Qz(0, ht)[1] - 28), "Ruuvipenkin pohja nousee X+:aan, joten penkissä pinta on koneen tasossa.", fill="black", font=F)
wz = cmp10(L, TOPP) if a.pehmike_kallistus else TOPP
if TASKU:
    x0w, x1w = Qz(L, 0)[0], Qz(L + a.seina, 0)[0]
    d.rectangle([x0w, Qz(0, LZ1)[1], x1w, Qz(0, 12.0)[1]], fill="#e0453a", outline="black")
    d.rectangle([Qz(L - PL, 0)[0], Qz(0, LZ1)[1], x0w, Qz(0, LZ0)[1]], fill="#e0453a", outline="black")
    d.rectangle([Qz(L - 22, 0)[0], Qz(0, ZS + T)[1], x0w, Qz(0, ZS)[1]], fill="#cfd8dc", outline="black")
    d.text((Qz(L - 22, 0)[0] + 4, Qz(0, ZS + T)[1] + 2), "latta", fill="black", font=F)
    d.text((Qz(L - PL, 0)[0] - 60, Qz(0, LZ1)[1] - 22), "huuli + takaseinä (pehmike)", fill="black", font=F)
else:
    x0w, x1w = Qz(LT, 0)[0], Qz(L, 0)[0]
    d.rectangle([x0w, Qz(0, wz)[1], x1w, Qz(0, 12.0)[1]], fill="#e0453a", outline="black")
if not TASKU:
    d.text((x0w + 4, Qz(0, wz)[1] - 40), "seinä (pehmike)", fill="black", font=F)
    d.text((Qz(XS, STOPP)[0] - 10, Qz(XS, STOPP)[1] - 22), "stoppari", fill="black", font=F)
d.line([Qz(-12, 15.5), Qz(-2, 15.5)], fill="darkred", width=3)
d.polygon([Qz(-2, 15.9), Qz(-2, 15.1), Qz(-0.6, 15.5)], fill="darkred")
d.text((Qz(-14, 15.5)[0], Qz(-14, 15.5)[1] + 8), "tuki sisään", fill="darkred", font=F)
d.text((Qz(0, 12)[0], Qz(0, 12)[1] + 6), "X 0", fill="black", font=F)
d.text((Qz(LT, 12)[0] - 30, Qz(LT, 12)[1] + 6), f"X {LT:g}", fill="black", font=F)
d.text((Qz(L, 12)[0] + 2, Qz(L, 12)[1] + 6), f"{L:g}", fill="black", font=F)
info = ([f"Tasku: huulet X {L - PL:g}…{L:g} latan reunojen päällä (alapinta {LZ0:.2f}), takaseinä X {L:g}, latan pää X {L:g}",
         f"Tuki {L:g} mm, ura X {L - TG:g}…{L:g}, pinta tulosteessa {min(corners.values()):.2f}…{max(corners.values()):.2f} -> {ZS:g}",
         f"Pehmikkeet {TOPP:g} -> {TOP:g}, kansi leuan päällä, T-kieleke loveen",
         "Kokoonpano: pehmikkeet leukoihin, tuki X−-päästä takaseinään, latta tuelle ja",
         "työnnetään +X huulten alle takaseinään asti, kiristys.",
         "Tulostus: tuki pystyyn (tuet vain koukkuuriin), pehmikkeet pystyyn X+-pää alustaa vasten."] if TASKU else None) or [f"Tuen pinta tulosteessa {min(corners.values()):.3f}…{max(corners.values()):.3f}, tasataan {ZS:g}:aan (tasausvara {FA:g} keskellä)",
        f"Stoppari {STOPP:g} -> {STOP_TOP:g}, pehmikkeet {TOPP:g} -> {TOP:g} (tasataan samalla), ura {ZS - GROOVE_D:g}, latta {ZS + T:g}",
        ("Pehmikkeet kallistettuna" if a.pehmike_kallistus else "Pehmikkeet tasaisina") + f", T-kieleke loveen Y {yo:g}…{TO:g} Z 0…{TH:g}",
        "Kokoonpano: pehmikkeet leukoihin (kieleke loveen), tuki liu'utetaan X−-päästä",
        "koukkuihin stopparinpään seiniin asti, Y+-nasta koneen Y+-suuntaan, latta stopparia vasten, kiristys.",
        "Tulostus: tuki ylösalaisin, tuet yläpintaan (jäljet tasataan), urat aukeavat ylös;",
        "pehmikkeet pystyyn X+-pää alustaa vasten (profiili kerroksen tasossa, kansi ilman tukia)."]
for i, t in enumerate(info):
    d.text((ox - 20, 400 + i * 22), t, fill="black", font=F)
if not V5:
    img.save(os.path.join(HERE, "pidike_v4.png"))


# --- pehmikkeiden omat kuvat: pidike_pehmike_v4_Yplus.png ja _Yminus.png ---
def pad_image(sg, path):
    name = "Y+" if sg > 0 else "Y−"
    im = Image.new("RGB", (1500, 720), "white"); g = ImageDraw.Draw(im)
    g.text((14, 10), f"Pehmike {name} (pidike_pehmike_v4_{'Yplus' if sg > 0 else 'Yminus'}.stl), 2 eri kappaletta: Y+ ja Y− ovat"
           " toistensa peilikuvat, seinä molemmissa stopparin päässä", fill="black", font=FB)
    # 1) poikkileikkaus = asennus- ja tulostusasento (T:n poikkipalkki eli pohja alhaalla)
    S1 = 18.5; c1 = 20 + (13 if sg > 0 else 28) * S1; b1 = 600
    Pp = lambda y, z: (c1 + y * S1, b1 - z * S1)
    g.text((20, 44), "Poikkileikkaus, katse X−-suuntaan, Y+ oikealle (asennettuna)", fill="black", font=FB)
    g.rectangle([10, b1, 770, b1 + 10], fill="#dddddd")
    g.text((20, b1 + 14), "tulostusalusta / ruuvipenkin pohja", fill="gray", font=F)
    jaw_s = [(sg * y, z) for y, z in jaw]
    g.polygon([Pp(y, z) for y, z in jaw_s], fill="#bbbbbb", outline="#888888")
    g.text((Pp(sg * (yo + 2.5), 10)[0] - 20, Pp(0, 10)[1]), "leuka", fill="black", font=FB)
    tps = [(y, z) for y, z in tuki_profile(ht) if sg * y >= -0.01] + [(0, 0)]
    tuki_half = [(y, z) for y, z in tuki_profile(ht)]
    g.polygon([Pp(y, z) for y, z in tuki_half], fill="#f3e2b0", outline="#c9b37a")
    g.text((Pp(-sg * 3, 10)[0] - 30, Pp(0, 10)[1]), "tuki", fill="#8a7440", font=FB)
    capq = CAP_P if sg > 0 else CAP_M
    if TASKU:
        bgq = a.pohjarako if capq else 0.0
        bwq = [(LIP_IN, bgq), (WO, bgq), (WO, TOPP), (yo, TOPP), (yo, LZ1), (LIP_IN, LZ1)]
        g.polygon([Pp(sg * y, z) for y, z in bwq], fill="#f6d0cc", outline="#c0302a")
        g.polygon([Pp(sg * y, z) for y, z in profiles(capq, (YL, LZ0, LZ1))[0]], fill="#ee9a92", outline="#c0302a")
        g.polygon([Pp(sg * y, z) for y, z in [(-10, ZS), (10, ZS), (10, ZS + T), (-10, ZS + T)]], outline="#555555")
        g.text((Pp(-sg * 2, ZS + T)[0] - 30, Pp(0, ZS + T)[1] - 20), "latta", fill="#555555", font=F)
    else:
        wl = [Pp(sg * y, z) for y, z in wall_profile]
        g.polygon(wl, fill="#f6d0cc", outline="#c0302a")
    pp = [(sg * y, z) for y, z in pad_profile]
    g.polygon([Pp(y, z) for y, z in pp], fill="#e0453a", outline="black")
    t5 = "huuli (keskisävy), takaseinä (vaalea)" if TASKU else "seinä (vaalea)"; g.text((Pp(sg * LIP_IN, 20.2)[0] + (-8 - 7 * len(t5) if sg > 0 else 8), Pp(0, 20.2)[1]), t5, fill="#c0302a", font=F)
    ax0, ax1 = Pp(sg * 11, 12), Pp(sg * 2, 12)
    g.line([ax0, ax1], fill="darkblue", width=4)
    g.polygon([ax1, (ax1[0] + sg * 12, ax1[1] - 7), (ax1[0] + sg * 12, ax1[1] + 7)], fill="darkblue")
    g.text((min(ax0[0], ax1[0]), ax0[1] + 10), "tuki tähän suuntaan", fill="darkblue", font=F)
    lab2 = lambda y, z, t, dx, dy: (g.ellipse([Pp(y, z)[0] - 3, Pp(y, z)[1] - 3, Pp(y, z)[0] + 3, Pp(y, z)[1] + 3], fill="black"),
                                     g.text((Pp(y, z)[0] + dx, Pp(y, z)[1] + dy), t, fill="black", font=F))
    R_ = lambda t: 8 if sg > 0 else -8 - 7 * len(t)       # teksti ulkosivulle
    I_ = lambda t: -8 - 7 * len(t) if sg > 0 else 8       # teksti sisäsivulle
    t1 = f"kieleke loveen {TO - yo:.2f}"; lab2(sg * TO, TH, t1, R_(t1), 8)
    t2 = "koukku tuen uraan"; lab2(sg * HOOK_Y0, HOOK_H, t2, I_(t2), -22)
    t3 = f"yläpinta {TOPP:g} -> {TOP:g}"; lab2(sg * (yo - 1.5), TOPP, t3, I_(t3) + (0 if sg > 0 else 0), -46)
    if CAP_P if sg > 0 else CAP_M:
        t6 = f"kansi: harja {JT + a.kansi_paksuus:g}, alapinta leuan päällä {JT:g}"; lab2(sg * (yo + 0.8), JT + a.kansi_paksuus, t6, 10 if sg < 0 else -40, -52)
    t4 = "nokka (latan reuna)"; lab2(sg * yi, TOPP - LEAD, t4, I_(t4), -22)
    g.text((20, 650), f"Koneen Y-suunta: {'Y+ oikealle' if sg > 0 else 'Y+ oikealle, tämä pehmike vasemmalla'}. "
           "T:n poikkipalkki = pohja, kansi leuan päälle. Tulostus pystyyn X+-pää alustaa vasten.", fill="black", font=F)
    # 2) ylhäältä X-Y
    S3 = 8.5; ox3, oy3 = 830, (420 if sg > 0 else 90)
    Pt = lambda x, y: (ox3 + x * S3, oy3 - y * S3 * 1.6)
    g.text((ox3 - 20, 44), "Ylhäältä (X-Y), Y-mitat 1,6x", fill="black", font=FB)
    def rect(x0, x1, y0, y1, fill, out="black"):
        A, B = Pt(x0, sg * y0), Pt(x1, sg * y1)
        g.rectangle([min(A[0], B[0]), min(A[1], B[1]), max(A[0], B[0]), max(A[1], B[1])], fill=fill, outline=out)
    rect(0, LT, 0, yr, "#f3e2b0", "#c9b37a")
    rect(0, LT, HOOK_Y0, HOOK_Y1, "#f08a80"); rect(0, LT, HOOK_Y1, yi, "#f5b3ab"); rect(0, L, yi, yo, "#e0453a")
    cap_on = CAP_P if sg > 0 else CAP_M
    if cap_on:
        rect(0, L, yo, yo + a.kansi_leveys, "#fbe3e0", "#c0302a")
        g.text((Pt(10, 0)[0], Pt(0, sg * (yo + a.kansi_leveys - 1.4))[1] - 8), "kansi leuan päällä (alapinta leuan yläpintaa vasten)", fill="#c0302a", font=F)
    rect(0, L, yo, TO, "#f08a80")
    if TASKU:
        rect(L - PL, L, YL, yi, "#c0302a"); rect(L, L + a.seina, LIP_IN, WO, "#c0302a")
        g.text((Pt(L - PL, 0)[0] - 250, Pt(0, sg * (YL + 1.0))[1] - 8), f"huuli latan päällä X {L - PL:g}…{L:g}", fill="black", font=F)
    else:
        rect(LT, L, LIP_IN, yo, "#c0302a")
    rect(-a.seina, 0, yi + 0.1, yo, "#c0302a"); rect(-a.seina, -a.leuka_vali, yo, WO, "#c0302a")
    if not TASKU:
        rect(L, L + a.seina, yi + 0.1, WO, "#c0302a")
    g.text((Pt(L + a.seina, 0)[0] - 90, Pt(0, sg * (yo + a.kansi_leveys + 2.2))[1] - 8), "takaseinä" if TASKU else "X+-kieleke", fill="black", font=F)
    g.text((Pt(-a.seina, 0)[0] - 10, Pt(0, sg * (yo + a.kansi_leveys + 2.2))[1] - 8), "X−-kieleke (ulkosivu)", fill="black", font=F)
    g.text((Pt(2, 0)[0], Pt(2, sg * yr * 0.5)[1] - 8), "tuki (ei kuvassa kokonaan)", fill="#8a7440", font=F)
    for txt, yy in (("koukku", (HOOK_Y0 + HOOK_Y1) / 2), ("jalka", (HOOK_Y1 + yi) / 2), ("pehmike, täysi korkeus", (yi + yo) / 2),
                    ("kieleke loveen", (yo + TO) / 2)):
        g.text((Pt(20, 0)[0], Pt(0, sg * yy)[1] - 8), txt, fill="black", font=F)
    g.text((Pt(LT, 0)[0] - 300, Pt(0, sg * 1.0)[1] - 8), (f"takaseinä X {L:g}: tuki ja latta pysähtyvät" if TASKU else f"seinä X {LT:g}…{L:g}: tuki pysähtyy tähän"), fill="black", font=F)
    g.text((Pt(L, 0)[0] - 90, Pt(0, -sg * 2.5)[1] - 8), "X+ = stopparin pää", fill="black", font=F)
    g.text((Pt(0, 0)[0] - 10, Pt(0, -sg * 2.5)[1] - 8), "X 0: tuki liu'utetaan tästä sisään", fill="black", font=F)
    g.text((ox3 + 60, 600), f"Pituus X {-a.seina:g}…{L + a.seina:g}: leuka {L:g} kielekkeiden välissä, tuki {LT:g}, korkeus {TOPP:g} -> {TOP:g}.", fill="black", font=F)
    g.text((ox3 + 60, 622), f"Kielekkeet leuan päätyjen yli Y {yi + 0.1:g}…{WO:g}: X−:ssä {a.leuka_vali:g} väli, X+ leuan päätyä vasten.", fill="black", font=F)
    im.save(path)


if not V5:
    pad_image(1, os.path.join(HERE, "pidike_pehmike_v4_Yplus.png"))
    pad_image(-1, os.path.join(HERE, "pidike_pehmike_v4_Yminus.png"))


# --- taskun lähikuva: pidike_tasku.png ---
if TASKU:
    im = Image.new("RGB", (1500, 640), "white"); g = ImageDraw.Draw(im)
    g.text((14, 10), "Tasku latan päälle (pehmikkeiden X+-pää). Mitat mm, mittakaava todellinen", fill="black", font=FB)
    # sivukuva X-Z, X 52…71
    S4 = 30; ox4, b4 = 40 - 52 * S4, 560
    Q4 = lambda x, z: (ox4 + x * S4, b4 - (z - 15.0) * S4 * 1.0)
    g.text((40, 40), "Sivukuva X-Z Y ±8:n kohdalla (huulen alla)", fill="black", font=FB)
    g.polygon([Q4(52, 15), Q4(L - TG, 15), Q4(L - TG, ht), Q4(52, ht)], fill="#e8c46a", outline="black")
    g.polygon([Q4(L - TG, 15), Q4(L, 15), Q4(L, ht - FA - GROOVE_D), Q4(L - TG, ht - FA - GROOVE_D)], fill="#e8c46a", outline="black")
    g.line([Q4(52, ZS), Q4(L - TG, ZS)], fill="red", width=2)
    g.polygon([Q4(52, ZS), Q4(L, ZS), Q4(L, ZS + T), Q4(52, ZS + T)], fill="#cfd8dc", outline="black")
    g.polygon([Q4(L - PL, LZ0 + 0.4), Q4(L - PL + 0.8, LZ0 + 0.4), Q4(L - PL + 0.8, LZ0), Q4(L, LZ0), Q4(L, LZ1), Q4(L - PL, LZ1)],
              fill="#e0453a", outline="black")
    g.polygon([Q4(L, 15), Q4(L + a.seina, 15), Q4(L + a.seina, LZ1), Q4(L, LZ1)], fill="#e0453a", outline="black")
    for txt, (x, z), dx, dy in [(f"tuki, tasataan {ZS:g}", (53, ZS - 1.0), 0, 0), (f"ura X {L - TG:g}…{L:g}", (L - TG, ZS - 2.5), 6, 0),
                                (f"latta (pää X {L:g})", (53, ZS + 1.8), 0, 0), (f"huuli, alapinta {LZ0:.2f} (latta + {a.huuli_vali:g})", (L - PL, LZ1), -330, -6),
                                (f"takaseinä X {L:g}…{L + a.seina:g}", (L, LZ1), 20, -26), ("sisääntulo porrastettu", (L - PL, LZ0 + 0.4), -190, 6)]:
        X_, Z_ = Q4(x, z); g.text((X_ + dx, Z_ + dy), txt, fill="black", font=F)
    # poikkileikkaus huulen kohdalta
    S5 = 15; c5, b5 = 1130, 560
    P5 = lambda y, z: (c5 + y * S5, b5 - (z - 15.0) * S5 * 2.0)
    g.text((830, 40), f"Poikkileikkaus X {L - 1.5:g} (huulen kohta), Z 2x", fill="black", font=FB)
    g.polygon([P5(y, max(z, 15)) for y, z in tuki_profile(ht - FA - GROOVE_D) if True], fill="#e8c46a", outline="black")
    g.polygon([P5(-10, ZS), P5(10, ZS), P5(10, ZS + T), P5(-10, ZS + T)], fill="#cfd8dc", outline="black")
    for sg_ in (1, -1):
        pr = profiles(CAP_P if sg_ > 0 else CAP_M, (YL, LZ0, LZ1))[0]
        g.polygon([P5(sg_ * y, max(z, 15)) for y, z in pr], fill="#e0453a", outline="black")
    g.text((P5(-3, ZS + T)[0], P5(0, ZS + T)[1] + 6), "latta", fill="black", font=F)
    g.text((P5(YL, LZ1)[0] - 40, P5(0, LZ1)[1] - 22), f"huuli Y {YL:g}…{yi:g}", fill="black", font=F)
    g.text((830, 600), "Latan keskiosa (Y ±7) jää auki. Huulet estävät pään nousun, takaseinä määrää X:n.", fill="black", font=F)
    im.save(os.path.join(HERE, "pidike_tasku.png"))
