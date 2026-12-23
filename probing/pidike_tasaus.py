#!/usr/bin/env python3
# Pidikkeen tuen tasaus koneen XY-tasoon latan probauksen perusteella.
#   python3 pidike_tasaus.py [--paksuus mm] [--max mm] [--alku mm] [--askel mm] [--viimeiset 0.04,0.02]
#                            [--sivu mm] [--sivu-viim mm] [--F] [--F-viim] [--S] [--rot astetta] [--y mm]
# Lähtötiedot pidike_tila.json:sta (pidike_probaus.py): pintaverkko, G58 ja latan paksuus T.
# Tuen yläpinta = latan pinta - T (latta lepää tuen päällä). Tasaus syvimpään kohtaan - lisa, jolloin koko tuki
# puhdistuu, enintään --max syvältä korkeimmasta kohdasta. Varovainen aloitus: ensimmäinen kerros --alku mm
# arvioidun korkeimman kohdan yläpuolella (paksuus on arvio), kerrokset --askel, lopuksi viimeistelykerrokset
# tiheämmällä rivivälillä ja hitaammalla syötöllä. Kaikki rivit +X-suuntaan, Y-askeleet +Y (välys ei vaikuta).
# Latta otetaan pois ennen ajoa. Terä on sama kuin viimeisimmässä probauksessa (ei tappi).
# Alue: X pidikkeen vapaan pään ulkopuolelta stopparin uraan, 0,6 mm stopparin pinnasta (STOP_SIDE):
#   stoppari X+ -> rivit alkavat vapaasta päästä, syöksy ilmassa;
#   stoppari X- -> rivit alkavat stopparin päästä +X:ään, syöksy kerroksen syvyydeltä (0,1/0,04/0,02) tukeen
#   uran reunalle, ensimmäinen kerros ilmassa. Paikoitus +X:stä, joten 0,6 mm:n vara stopparista pitää.
# Y +-(--y) terän keskipisteen rajana (oletus 8,4: terän reuna 10,0, osuu pehmikkeiden reunaan 0,1 mm).
# Siirrot: XY ensin koneen turvakorkeudessa (G53 Z-5) pidikkeen ulkopuolelle, sitten alas; rivien välissä
# siirtokorkeus 3 mm tuen korkeimman kohdan yläpuolella (stoppari ja pehmikkeet alittuvat).
# Ajon jälkeen: latta takaisin ja pidike_probaus.py tarkistus --paksuus T.
import argparse, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pidike_probaus import BILIN, FIX_HALF, Fit, LATTA_T, R, STATE, STOP_GAP, STOP_SIDE, XS

OUT = os.path.join(HERE, "pidike_tasaus.nc")
FLAT = 9.2              # tuen tasainen osa +-Y (../latta_pidike/pidike.py: yr - CHAMF + FACE_ALLOW)
GROOVE_X = STOP_GAP - 2.0   # uran alku: tuen tasainen osa päättyy tähän
STOP_H = 2.0            # stopparin korkeus tuen yläpinnasta (../latta_pidike/pidike.py)
STOP_MARGIN = 0.6       # terän reunan etäisyys stopparin pinnasta (stoppari määrää latan X-paikan)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paksuus", type=float, help="latan paksuus (oletus: tallennettu T, muuten 3,0)")
    ap.add_argument("--max", type=float, default=1.0, help="suurin sallittu tasaussyvyys korkeimmasta kohdasta")
    ap.add_argument("--lisa", type=float, default=0.05, help="syvimmän kohdan alle, jotta koko tuki puhdistuu")
    ap.add_argument("--alku", type=float, default=0.3, help="ensimmäinen kerros näin paljon arvioidun pinnan yläpuolella")
    ap.add_argument("--askel", type=float, default=0.1, help="rouhintakerroksen syvyys")
    ap.add_argument("--viimeiset", default="0.04,0.02", help="viimeistelykerrosten syvyydet ylhäältä alas, mm")
    ap.add_argument("--sivu", type=float, default=1.2, help="rivien väli rouhinnassa")
    ap.add_argument("--sivu-viim", type=float, default=0.8, help="rivien väli viimeistelyssä")
    ap.add_argument("--F", type=float, default=600); ap.add_argument("--F-viim", type=float, default=450)
    ap.add_argument("--S", type=int, default=8000)
    ap.add_argument("--rot", type=float, default=0.0, help="rivien suunta astetta koneen X:stä (oletus 0)")
    ap.add_argument("--jo-z", type=float, help="jo tasattu G58-taso: ensimmäinen kerros sen alle (jatkoajo)")
    ap.add_argument("--loppu", type=float, help="lopputaso G58 Z (ohittaa arvion), esim. jatkoajossa syvemmälle")
    ap.add_argument("--out", default=OUT, help="tiedosto (oletus pidike_tasaus.nc)")
    ap.add_argument("--y", type=float, default=8.4, help="terän keskipisteen raja +-Y latan keskilinjasta")
    a = ap.parse_args()
    st = json.load(open(STATE))
    if st.get("stoppari", "X+") != XS:
        sys.exit(f"pidike_tila.json on stopparilla {st.get('stoppari', 'X+')}, nyt {XS}: aja ensin pidike_probaus.py kalibroi")
    if str(st.get("tera", "")).startswith("tappi"):
        sys.exit("Viimeisin probaus on tehty tapilla. Vaihda jyrsin ja aja ensin pidike_probaus.py pika tai pitka.")
    pts = [(x, y, z) for x, y, z in st["verkko"] if z is not None]
    if len(pts) < 4:
        sys.exit("Pintaverkossa liian vähän pisteitä")
    cx, cy = st["xy"]; zc = st["zc"]; rot = a.rot
    W = st.get("reunat", {}).get("leveys") or 20.0
    flat = FLAT + (W - 20.0) / 2                  # leveämmän latan tuki on (W - 20)/2 leveämpi per puoli (pidike_v4.py --leveys)
    T = a.paksuus if a.paksuus is not None else (st.get("T") or LATTA_T)
    surf = Fit(pts, BILIN, *st["xy"])
    # pintamalli on edellisen terän kehyksessä: siirretään niin, että keskikohta = tämän terän zc
    shift = zc - surf(cx, cy)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    to_m = lambda u, v: (cx + u * ca - v * sa, cy + u * sa + v * ca)            # rivien kehys -> kone
    S = STOP_SIDE                                                               # latan u -> rivien u: S * u
    support = lambda u, v: surf(*to_m(S * u, v)) + shift - T - zc               # u latan suunnassa, + = stoppari
    us = [-FIX_HALF + i * (GROOVE_X + FIX_HALF) / 40 for i in range(41)]
    vs = [-flat + i * 2 * flat / 10 for i in range(11)]
    vals = [support(u, v) for u in us for v in vs]
    lo, hi = min(vals), max(vals)
    zt = lo - a.lisa if a.loppu is None else a.loppu
    note = ""
    if a.loppu is None and hi - zt > a.max:
        zt = hi - a.max
        clean = sum(v >= zt for v in vals) / len(vals)
        note = f"HUOM: täysi puhdistus vaatisi {hi - lo + a.lisa:.3f} mm. Rajattu {a.max} mm:iin: noin {clean:.0%} pinnasta puhdistuu."
    corners = {n: support(u, v) for n, (u, v) in
               {"vapaa Y-": (-FIX_HALF, -flat), "stoppari Y-": (GROOVE_X, -flat), "vapaa Y+": (-FIX_HALF, flat),
                "stoppari Y+": (GROOVE_X, flat)}.items()}

    finals = sorted((float(v) for v in a.viimeiset.split(",") if v.strip()), reverse=True)
    x0, x1 = sorted((S * (-FIX_HALF - R - 2.0), S * (STOP_GAP - R - STOP_MARGIN)))   # rivit aina x0 -> x1 (+X)
    ym = a.y
    rows = lambda step: [-ym + i * 2 * ym / (max(2, math.ceil(2 * ym / step) + 1) - 1)
                         for i in range(max(2, math.ceil(2 * ym / step) + 1))]
    # kerrokset: rouhinta ylhäältä (hi + alku) askelella, kunnes viimeistely jää jäljelle
    fin_total = sum(finals)
    levels, z = [], (hi + a.alku) if a.jo_z is None else a.jo_z
    while z - a.askel > zt + fin_total + 1e-6:
        z -= a.askel
        levels.append((z, "rouhinta", a.sivu, a.F))
    z_r = zt + fin_total
    if not levels or abs(levels[-1][0] - z_r) > 1e-6:
        levels.append((z_r, "rouhinta", a.sivu, a.F))
    z = z_r
    for d in finals:
        z -= d
        levels.append((z, "viimeistely", a.sivu_viim, a.F_viim))
    safe = hi + STOP_H + 1.0      # stopparin yläpinta noin tuki + 2 mm, pehmikkeet tätä alempana
    # GRBL: rivi enintään 80 merkkiä, vain ASCII. Jokainen liikerivi valitsee G90 G58 itse, joten hylätty
    # tai pudonnut asetusrivi ei voi siirtää ajoa toiseen koordinaatistoon (8.11.: error:11 alun riveillä).
    xy = lambda u, v: f"X{u * ca - v * sa:.3f} Y{u * sa + v * ca:.3f}"
    asc = lambda t: t.translate(str.maketrans("äöåÄÖÅ", "aoaAOA")).encode("ascii", "replace").decode()
    mv = lambda t: "G90 G58 " + t
    L = ["(TUEN TASAUS, G58)",
         asc(f"(PROBAUS {st.get('aika')})"),
         asc(f"(TERA {st.get('tera') or '-'})"),
         f"(LATAN PAKSUUS {T:.3f}{' ARVIO' if a.paksuus is None and not st.get('T') else ''})",
         f"(G58 X{cx:.3f} Y{cy:.3f} Z{zc:.3f})",
         f"(TUKI Z {lo:.3f} ... {hi:.3f}, LOPPU Z {zt:.3f})",
         "(LATTA POIS ENNEN AJOA)",
         f"(STOPPARI {XS}, " + ("SYOKSY ILMASSA" if S > 0 else "SYOKSY KERROKSEN SYVYYS") + ": TARKISTA)",
         "G21", "G17", "G94", "G90 G58", "G53 G0 Z-5", mv(f"G0 {xy(x0 - 1.5, -ym - 1.5)}"), f"M3 S{a.S}", "G4 P3",
         mv(f"G0 Z{safe:.3f}")]
    cut_len = 0.0
    for z, kind, step, feed in levels:
        L.append(f"({kind.upper()} Z{z:.3f})")
        for k, v in enumerate(rows(step)):
            L += [mv(f"G0 Z{safe:.3f}"), mv(f"G0 {xy(x0 - 1.5, v - (1.5 if k == 0 else 0))}"), mv(f"G0 {xy(x0, v)}"),
                  mv(f"G1 Z{z:.3f} F{feed / 3:.0f}"), mv(f"G1 {xy(x1, v)} F{feed:.0f}")]
            cut_len += (x1 - x0) / feed
        L.append(mv(f"G0 Z{safe:.3f}"))
    L += ["G53 G0 Z-5", "M5", "M30"]
    bad = [(i + 1, t) for i, t in enumerate(L) if len(t) > 70 or not t.isascii()]
    if bad:
        sys.exit(f"Ohjelmassa liian pitkiä tai ei-ASCII-rivejä (GRBL hylkää): {bad[:3]}")
    open(a.out, "w").write("\n".join(L) + "\n")
    print(f"Tuen yläpinta arvio G58:ssa {lo:+.3f} … {hi:+.3f} (vaihtelu {hi - lo:.3f}), latan paksuus {T:.3f}"
          + (" (arvio, mittaa mikrometrillä)" if a.paksuus is None and not st.get("T") else ""))
    print("Tuen kulmat: " + "  ".join(f"{k} {v:+.3f}" for k, v in corners.items()))
    nr, nf = sum(1 for l in levels if l[1] == "rouhinta"), len(finals)
    print(f"Kerrokset: {nr} rouhintaa à {a.askel} mm (ensimmäinen {levels[0][0]:+.3f}, {levels[0][0] - hi:+.2f} mm"
          f" arvioidun korkeimman kohdan kohdalta) + {nf} viimeistelyä {', '.join(f'{d:g}' for d in finals)} mm")
    print(f"Loppu Z {zt:+.3f}: syvyys enintään {hi - zt:.3f} mm korkeimmasta kohdasta. Rivit Y ±{ym:.2f} (terän reuna"
          f" ±{ym + R:.2f}), X {x0:.2f} … {x1:.2f} (terän reuna {STOP_MARGIN} mm stopparista).")
    print(f"Leikkuuaika noin {cut_len:.0f} min + pikaliikkeet; F{a.F:.0f}/F{a.F_viim:.0f} S{a.S}")
    if note:
        print(note)
    print(f"Kirjoitettu {a.out}. Ota latta pois, aja Candlessa (G58), laita latta takaisin ja aja"
          f" pidike_probaus.py tarkistus --paksuus <mikrometrillä mitattu>")


if __name__ == "__main__":
    main()
