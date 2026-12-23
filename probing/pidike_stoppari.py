#!/usr/bin/env python3
# Stopparin yläpinnan tasaus tuen tasauksen jälkeen: stoppari takaisin STOP_H (2 mm) tuen pinnan yläpuolelle,
# eli noin 1 mm latan pinnan alle, jotta stopparipään voi taas probata ylhäältä.
#   python3 pidike_stoppari.py [--paksuus mm] [--yli mm] [--korkeus mm] [--askel mm] [--F] [--S]
# Edellytys: viimeisin ajo jyrsimellä (pika-Z tai pitkä) latta paikallaan, jolloin G58 Z0 = latan pinta keskellä.
# Tasot latan pinnasta: tuki = -paksuus, stopparin nykyinen yläpinta noin tuki + --yli (8.11. tasauksen jälkeen
# 3,04 mm), tavoite tuki + --korkeus (2 mm, eli 1 mm latan pinnan alle). Latta pois ennen ajoa, G58 pysyy.
# Terän pohja ei laskeudu tason tuki + korkeus alle, joten latan puoleinen pystypinta jää sen alapuolelta koskematta
# (latta nojaa siihen), vaikka terän reuna kulkee pinnan kohdalla. Rivit X-suuntaan, aloitus uran päältä (ilmassa).
import argparse, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pidike_probaus import R, STATE, STOP_GAP, STOP_SIDE, XS

OUT = os.path.join(HERE, "pidike_stoppari.nc")
STOP_LEN = 4.0          # stopparin pituus X:ssä (../latta_pidike/pidike.py: XS…L = 12 mm, tasataan alku)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paksuus", type=float, help="latan paksuus (oletus tallennettu, muuten 3,0)")
    ap.add_argument("--yli", type=float, default=3.04, help="stopparin nykyinen yläpinta tuen pinnan yläpuolella (arvio)")
    ap.add_argument("--korkeus", type=float, default=2.0, help="stopparin korkeus tuen pinnasta tasauksen jälkeen")
    ap.add_argument("--varmuus", type=float, default=0.5, help="aloitus näin paljon arvioidun yläpinnan yläpuolelta")
    ap.add_argument("--askel", type=float, default=0.25)
    ap.add_argument("--y", type=float, default=8.4, help="terän keskipisteen raja +-Y")
    ap.add_argument("--F", type=float, default=500); ap.add_argument("--S", type=int, default=8000)
    a = ap.parse_args()
    st = json.load(open(STATE))
    if st.get("stoppari", "X+") != XS:
        sys.exit(f"pidike_tila.json on stopparilla {st.get('stoppari', 'X+')}, nyt {XS}: aja ensin pidike_probaus.py kalibroi")
    if str(st.get("tera", "")).startswith("tappi"):
        sys.exit("Viimeisin probaus on tehty tapilla: vaihda jyrsin ja aja pika-Z ensin (latta paikallaan).")
    cx, cy, zc = st["xy"][0], st["xy"][1], st["zc"]
    T = a.paksuus if a.paksuus is not None else (st.get("T") or 3.0)
    tuki = -T
    ylä = tuki + a.yli
    zt = tuki + a.korkeus
    # rivit aina +X: stoppari X+ -> alku uran päällä (syöksy ilmassa), stoppari X- -> alku stopparin ulkopäässä
    # (syöksy kerroksen syvyydeltä stopparin päälle, ensimmäinen kerros ilmassa); terän reuna 0,4 mm stopparin pinnasta
    x0, x1 = sorted((STOP_SIDE * (STOP_GAP - R - 0.4), STOP_SIDE * (STOP_GAP + STOP_LEN + R + 0.5)))
    safe = ylä + 1.5
    n = max(2, math.ceil(2 * a.y / 1.2) + 1)
    rows = [-a.y + i * 2 * a.y / (n - 1) for i in range(n)]
    levels, z = [], ylä + a.varmuus
    while z - a.askel > zt + 1e-6:
        z -= a.askel
        levels.append(z)
    levels.append(zt)
    mv = lambda t: "G90 G58 " + t
    mz = lambda z, f=None: mv(f"G{0 if f is None else 1} Z{z:.3f}" + ("" if f is None else f" F{f:.0f}"))
    L = [f"(STOPPARIN YLAPINNAN TASAUS, G58, STOPPARI {XS})", f"(G58 X{cx:.3f} Y{cy:.3f} Z{zc:.3f})",
         f"(STOPPARI Z {ylä:.2f} ARVIO -> {zt:.3f})", f"(TUKI Z {tuki:.3f}, LATTA POIS)",
         "G21", "G17", "G94", "G90 G58", "G53 G0 Z-5", mv(f"G0 X{x0 - 1.5:.3f} Y{rows[0] - 1.5:.3f}"),
         f"M3 S{a.S}", "G4 P3", mz(safe)]
    for z in levels:
        L.append(f"(KERROS Z{z:.3f})")
        for k, v in enumerate(rows):
            L += [mz(safe), mv(f"G0 X{x0 - 1.5:.3f} Y{v - (1.5 if k == 0 else 0):.3f}"),
                  mv(f"G0 X{x0:.3f} Y{v:.3f}"), mz(z, a.F / 3), mv(f"G1 X{x1:.3f} Y{v:.3f} F{a.F:.0f}")]
        L.append(mz(safe))
    L += ["G53 G0 Z-5", "M5", "M30"]
    bad = [t for t in L if len(t) > 70 or not t.isascii()]
    if bad:
        sys.exit(f"liian pitkiä tai ei-ASCII-rivejä: {bad[:2]}")
    open(OUT, "w").write("\n".join(L) + "\n")
    print(f"Stoppari G58 Z {ylä:+.2f} (arvio) -> {zt:+.3f} (latan paksuus {T:.3f}, tuki {tuki:+.3f}):"
          f" {len(levels)} kerrosta, aloitus {levels[0]:+.3f}."
          f" Rivit X {x0:.2f} … {x1:.2f}, Y ±{a.y:.2f} (terän reuna ±{a.y + R:.2f}), siirtokorkeus {safe:+.2f}.")
    print(f"Kirjoitettu {OUT}. Latta pois, aja Candlessa (G58).")


if __name__ == "__main__":
    main()
