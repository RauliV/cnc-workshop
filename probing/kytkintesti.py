#!/usr/bin/env python3
# Tact-kytkimen mittaus koneella (10.11.2026), kosketusproben v3 Z-kytkimen valintaa varten.
# Kytkimen navat GRBL:n probe-johtoon ja GND:hen (hauenleuka), terästä/tapista johto irti. Tappi painaa nappia.
#   python3 kytkintesti.py toisto [--n 20 --F 5 --haku 1.5 --nimi 3x4x2]
#       Tapin kärki 0,2–1 mm napin yläpuolelle. Laukaisu G38.3:lla alas, vapautus askeltamalla ylös (G38.4 ei toimi tässä GRBL:ssä), n kertaa.
#       -> laukaisukohdan hajonta, hystereesi (vapautus - laukaisu). Kytkin jäykällä alustalla (ei vaa'alla).
#   python3 kytkintesti.py voima --laukaisu Z [--yla 0.15 --ala 0.08 --askel 0.01 --nimi 3x4x2]
#       Kytkin vaa'alla. Askeleet laukaisu+yla -> laukaisu-ala ja takaisin; jokaisella askeleella kysytään
#       vaa'an lukema (g). Enter ilman lukua = ohita, q = lopeta (nosto). Ajetaan päätteessä (interaktiivinen).
# Tulokset: kytkintesti.csv (+ raakakosketukset pidike_kosketukset.csv:hen).
import argparse, csv, os, re, statistics, sys, time
from pidike_probaus import M, Stop, check_offsets, triple
from probe_loki import list_ports

ap = argparse.ArgumentParser()
ap.add_argument("tila", choices=["toisto", "voima"])
ap.add_argument("--n", type=int, default=20); ap.add_argument("--F", type=float, default=5.0)
ap.add_argument("--haku", type=float, default=1.5)
ap.add_argument("--yli", type=float, default=0.03, help="painallus laukaisun jälkeen ennen G38.4:ää"); ap.add_argument("--nimi", default="kytkin")
ap.add_argument("--laukaisu", type=float); ap.add_argument("--yla", type=float, default=0.15)
ap.add_argument("--ala", type=float, default=0.08); ap.add_argument("--askel", type=float, default=0.01)
a = ap.parse_args()
OUT = "kytkintesti.csv"


def save(rows):
    new = not os.path.exists(OUT)
    with open(OUT, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["aika", "kytkin", "tila", "i", "suunta", "Z", "voima_g"])
        w.writerows(rows)


def release(m, z_hit, step=0.002, maxup=0.15):
    """Vapautuskohta askeltamalla ylös: tämän koneen GRBL ajaa G38.4:n kuten G38.2:n (ALARM:4 kun kiinni),
    joten tila kysytään G38.3:lla (+step, ALARM:4 = yhä kiinni, ei liikettä; ok = auki, liikkui +step)."""
    z = z_hit
    while z < z_hit + maxup:
        m.send("G91"); out, last = m.send(f"G38.3 Z{step:.3f} F20", ok_alarm=True); m.g.cmd("G90")
        if last.startswith("ALARM:4"):
            m.drain(); m.g.cmd("$X"); m.drain(); m.g.cmd("G90")
            m.send("G91"); m.send(f"G1 Z{step:.3f} F20"); m.send("G90"); m.g.wait_idle()
            z += step
            continue
        if last != "ok":
            raise Stop(f"G38.3 -> {last}")
        m.g.wait_idle()
        return z                    # auki tässä korkeudessa (kysely nosti vielä +step)
    return None


port = next(p for p in list_ports() if "usb" in p.lower())
m = M(port, time.strftime("%Y-%m-%d %H:%M:%S") + f" kytkintesti {a.tila} {a.nimi}")
t0 = time.strftime("%Y-%m-%d %H:%M:%S")
rows = []
try:
    check_offsets(m); m.send("G21"); m.send("G90")
    z0 = m.mpos()[2]
    if a.tila == "toisto":
        m.tag = f"kytkin {a.nimi} haku"
        p = m.probe("Z", -a.haku, 30, must=False)
        if not p:
            m.go(z=z0); raise Stop(f"ei laukaisua {a.haku} mm:n haussa (johdot tai tappi liian korkealla)")
        zt = p[2]
        m.go(z=zt + 0.3)
        lau, vap = [], []
        for i in range(a.n):
            m.tag = f"kytkin {a.nimi} {i + 1}"
            m.go(z=zt + 0.15)                                    # aina samasta korkeudesta
            p = m.probe("Z", -0.4, a.F, must=False)
            if not p:
                m.miss(f"{m.tag}: ei laukaisua"); continue
            m.send("G91"); m.send(f"G1 Z{-a.yli:.3f} F{a.F:g}"); m.send("G90"); m.g.wait_idle()  # varmasti kiinni
            r = release(m, p[2] - a.yli)
            lau.append(p[2]); rows.append([t0, a.nimi, "toisto", i + 1, "alas", f"{p[2]:.4f}", ""])
            if r is not None:
                vap.append(r); rows.append([t0, a.nimi, "toisto", i + 1, "ylos", f"{r:.4f}", ""])
            print(f"  {i + 1:2d}  laukaisu Z{p[2]:9.4f}   vapautus " + (f"Z{r:9.4f}  hyst {(r - p[2]) * 1000:+5.0f} µm" if r is not None else "-"), flush=True)
        m.go(z=z0)
        save(rows)
        if lau:
            print(f"\nLaukaisu: ka {statistics.mean(lau):.4f}, vaihteluväli {(max(lau) - min(lau)) * 1000:.1f} µm,"
                  f" hajonta {statistics.pstdev(lau) * 1000:.1f} µm (n={len(lau)})")
            print(f"Ensimmäinen vs. muut: {(lau[0] - statistics.mean(lau[1:])) * 1000 if len(lau) > 1 else 0:+.1f} µm")
        if vap:
            h = [(v - l) * 1000 for l, v in zip(lau, vap)]
            print(f"Vapautus: ka {statistics.mean(vap):.4f}, hajonta {statistics.pstdev(vap) * 1000:.1f} µm,"
                  f" hystereesi {statistics.mean(h):+.0f} µm")
    else:
        if a.laukaisu is None:
            sys.exit("--laukaisu Z puuttuu (toisto-ajon keskiarvo)")
        zt = a.laukaisu
        if z0 < zt + a.yla:
            raise Stop(f"tappi on jo laukaisu+yla:n alapuolella (Z {z0:.3f}); nosta ensin")
        n_dn = int(round((a.yla + a.ala) / a.askel))
        zs = [zt + a.yla - k * a.askel for k in range(n_dn + 1)]
        zs += zs[-2::-1]
        m.go(z=zs[0] + 0.1); m.go(z=zs[0])
        print("Taaraa vaaka nyt (tappi ei kosketa). Syötä lukema grammoina, Enter = ohita, q = lopeta.")
        for i, z in enumerate(zs):
            m.go(z=z)
            suunta = "alas" if i <= n_dn else "ylos"
            s = input(f"  {i + 1:3d}/{len(zs)} {suunta:4s} Z{z:9.3f} ({(z - zt) * 1000:+5.0f} µm)  g? ").strip()
            if s.lower() == "q":
                break
            v = s.replace(",", ".")
            if v and not re.match(r"^-?\d+(\.\d+)?$", v):
                print("    ei luku, ohitettu"); v = ""
            rows.append([t0, a.nimi, "voima", i + 1, suunta, f"{z:.4f}", v])
        m.go(z=max(z0, zt + a.yla + 0.3))
        save(rows)
        print(f"Tallennettu {len(rows)} riviä: {OUT}")
except Stop as e:
    try:
        m.g.cmd("G90"); m.go(z=z0)
    except Exception:
        pass
    save(rows)
    sys.exit(f"KESKEYTETTY: {e}")
except KeyboardInterrupt:
    save(rows)
    raise
for s in m.misses:
    print("HUTI " + s)
