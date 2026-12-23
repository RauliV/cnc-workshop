#!/usr/bin/env python3
# Aiempien pidike_probaus-ajojen analyysi ja hakuparametrien suositukset.
#   python3 pidike_analyysi.py [--ajo "2026-11-08 11:29"] [--ei-tallennusta]
# Lukee pidike_ajo.log (ennusteet, reunat, huomiot) ja pidike_kosketukset.csv (jokainen kosketus).
# Kirjoittaa suositukset pidike_parametrit.json:iin; pidike_probaus.py käyttää niitä oletuksina, jos valintaa ei anneta.
# Ajo, jonka tarkkojen kosketusten vaihtelu on suuri (esim. Z-välys), jätetään suosituksista pois.
import argparse, csv, json, math, os, re, statistics as stat
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TXT = os.path.join(HERE, "pidike_ajo.log")
RAW = os.path.join(HERE, "pidike_kosketukset.csv")
OUT = os.path.join(HERE, "pidike_parametrit.json")

EDGE_BAD = 0.1            # reuna, jonka kohta poikkeaa suorasta enemmän, ei kelpaa reunasuositukseen
BAD_SPREAD = 0.006         # tarkkojen kosketusten vaihteluvälin mediaani, jonka yli ajo ei kelpaa suosituksiin
F_FINE = 5

RE_GRID = re.compile(r"verkko (\S+) (\S+): ennuste(?: \((\w+)\))? (-?[\d.]+) ±([\d.]+) -> (-?[\d.]+) \(ero ([+-][\d.]+)\)")
RE_EDGE = re.compile(r"(Y[+-]) X([+-]?\d+): ennuste (-?[\d.]+) ±([\d.]+) -> (-?[\d.]+) \(ero ([+-][\d.]+)\)")


def q(v, p):
    """Kvantiili ilman numpya."""
    if not v:
        return None
    v = sorted(v)
    k = (len(v) - 1) * p
    i = int(k)
    return v[i] + (v[min(i + 1, len(v) - 1)] - v[i]) * (k - i)


def secs(t):
    h, m, s = map(int, t.split(":"))
    return h * 3600 + m * 60 + s


def read_log():
    """Ajot ajolokista: otsikko, rivit (aika, teksti)."""
    runs, cur = [], None
    if not os.path.exists(TXT):
        return runs
    for line in open(TXT, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("===== "):
            parts = line[6:].split("  ", 1)
            cur = dict(id=parts[0].strip(), cmd=parts[1] if len(parts) > 1 else "", lines=[])
            runs.append(cur)
        elif cur is not None and re.match(r"\d\d:\d\d:\d\d  ", line):
            cur["lines"].append((line[:8], line[10:]))
    return runs


def read_raw():
    rows = defaultdict(list)
    if os.path.exists(RAW):
        for r in csv.DictReader(open(RAW, encoding="utf-8")):
            rows[r["ajo"][:19]].append(r)
    return rows


def analyse(run, raw):
    a = dict(id=run["id"], cmd=run["cmd"])
    a["tila"] = next((t for t in ("kalibroi", "pitka", "tarkistus") if f" {t}" in run["cmd"]), "?")
    a["tappi"] = "--tappi" in run["cmd"]
    m = re.search(r"--pudotus (\S+)", run["cmd"])
    a["pudotus"] = float(m.group(1)) if m else 0.15
    text = [t for _, t in run["lines"]]
    a["valmis"] = any(t.startswith("G58 =") for t in text)
    a["keskeytys"] = next((t for t in text if t.startswith("KESKEYTETTY")), "")
    times = [secs(t) for t, _ in run["lines"]]
    a["kesto_min"] = round((max(times) - min(times)) / 60, 1) if times else 0
    # tarkat kosketukset: ryhmitellään vaiheen mukaan (verkon piste / keskikohta)
    groups = defaultdict(list)
    probes = [r for r in raw if r["komento"].startswith("G38")]
    for r in probes:
        if r["F"] == str(F_FINE) and r["kontakti"] == "1":
            groups[r["vaihe"].split(" uusinta")[0]].append(float(r["PRB_Z"]))
    spreads = [max(v) - min(v) for v in groups.values() if len(v) >= 2]
    res = [x - stat.median(v) for v in groups.values() if len(v) >= 2 for x in v]
    a["toistot"] = dict(pisteita=len(spreads), vaihtelu_mediaani=q(spreads, 0.5), vaihtelu_max=max(spreads) if spreads else None,
                        hajonta=stat.pstdev(res) if len(res) > 2 else None)
    a["kelpaa"] = a["toistot"]["vaihtelu_mediaani"] is not None and a["toistot"]["vaihtelu_mediaani"] <= BAD_SPREAD
    # kosketukset ja aika vaiheittain (kosketusliikkeen kesto = matka / syöttö)
    phase = defaultdict(lambda: [0, 0.0])
    for r in probes:
        v = r["vaihe"]
        key = ("verkko" if v.startswith("verkko") else "keskikohta" if v.startswith("keskikohta") else
               "lähestyminen" if v.startswith("lähest") else v[:2] if v[:2] in ("Y-", "Y+") else "X+" if v.startswith("X+") else "muu")
        d = abs(float(r["matka"]))
        if r["kontakti"] == "1" and r["Z_alku"] and r["PRB_Z"]:
            d = float(r["Z_alku"]) - float(r["PRB_Z"])
        phase[key][0] += 1
        phase[key][1] += d / float(r["F"]) * 60
    a["vaiheet"] = {k: dict(kosketuksia=n, kosketusliike_s=round(t)) for k, (n, t) in phase.items()}
    a["kosketuksia"] = len(probes)
    a["huteja_verkossa"] = sum(1 for t in text if t.startswith("  HUTI verkko"))
    # verkon ennustevirheet
    g = [dict(src=mm.group(3) or "tämä", win=float(mm.group(5)), ero=float(mm.group(7))) for t in text if (mm := RE_GRID.search(t))]
    a["verkko"] = g
    # reunat: ennustevirhe (pois lukien ensimmäinen kohta), levitykset, heikot kohdat, poikkeama suorasta
    e = defaultdict(list)
    for t in text:
        mm = RE_EDGE.search(t)
        if mm:
            e[mm.group(1)].append(dict(x=int(mm.group(2)), win=float(mm.group(4)), t=float(mm.group(5)), ero=float(mm.group(6))))
    a["reunat"] = dict(e)
    a["levitykset"] = sum("haarukka levitetään" in t for t in text)
    a["heikot"] = sum("heikko kohta, haetaan ulompaa" in t for t in text)
    dev = {}
    for side, pts in e.items():
        if len(pts) >= 3:
            n = len(pts); mx = sum(p["x"] for p in pts) / n; my = sum(p["t"] for p in pts) / n
            k = sum((p["x"] - mx) * (p["t"] - my) for p in pts) / (sum((p["x"] - mx) ** 2 for p in pts) or 1)
            dev[side] = [round(p["t"] - (my + k * (p["x"] - mx)), 4) for p in pts]
    a["poikkeama_suorasta"] = dev
    return a


def recommend(ok):
    """Suositukset kelvollisista ajoista. Jokaisen perusteena oleva luku tallennetaan mukaan."""
    rec, why = {}, {}
    spreads = [r["toistot"]["vaihtelu_mediaani"] for r in ok]
    sd = [r["toistot"]["hajonta"] for r in ok if r["toistot"]["hajonta"]]
    if sd:
        s = max(sd)
        # mediaanin keskivirhe ~ 1,25 s / sqrt(n): 3 toistoa riittää, kun se jää alle 0,002 mm
        n = next(k for k in (3, 5, 7, 9) if 1.25 * s / math.sqrt(k) <= 0.002 or k == 9)
        rec["toistot"] = n
        why["toistot"] = f"kosketuksen hajonta {s:.4f} mm, vaihteluvälin mediaani {max(spreads):.4f} mm"
    ge = [abs(g["ero"]) for r in ok for g in r["verkko"]]
    gp = [abs(g["ero"]) for r in ok for g in r["verkko"] if g["src"] == "edellinen"]
    base = gp if len(gp) >= 6 else ge
    if len(base) >= 6:
        rec["verkko_haarukka"] = round(max(0.05, 1.5 * q(base, 0.95)), 3)
        why["verkko_haarukka"] = (f"ennustevirheen 95 % kvantiili {q(base, 0.95):.4f} mm ({len(base)} pistettä, "
                                  f"{'edellisen ajon muodosta' if base is gp else 'kaikki ennusteet'})")
    good = [(r, side, pts) for r in ok for side, pts in r["reunat"].items()
            if max((abs(d) for d in r["poikkeama_suorasta"].get(side, [0])), default=0) <= EDGE_BAD]
    skipped = [f"{r['id'][11:16]} {side}" for r in ok for side in r["reunat"] if (r, side, r["reunat"][side]) not in good]
    ee = [abs(p["ero"]) for _, _, pts in good for p in pts[1:]]
    if len(ee) >= 4:
        rec["reuna_haarukka"] = round(max(0.1, 1.5 * q(ee, 0.9)), 3)
        why["reuna_haarukka"] = (f"reunaennusteen virheen 90 % kvantiili {q(ee, 0.9):.4f} mm ({len(ee)} kohtaa)"
                                 + (f"; pois jätetty epäsuorat reunat {', '.join(skipped)}" if skipped else ""))
    elif skipped:
        why["reuna_haarukka"] = f"ei suositusta: reunat {', '.join(skipped)} poikkeavat suorasta yli {EDGE_BAD} mm"
    rec["peruste"] = why
    rec["ajot"] = [r["id"] for r in ok]
    return rec


def fmt(v, d=4):
    return "—" if v is None else f"{v:.{d}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ajo", help="vain tämä ajo (alkuosa tunnisteesta, esim. '2026-11-08 11:29')")
    ap.add_argument("--ei-tallennusta", action="store_true", help="älä kirjoita pidike_parametrit.json:ia")
    a = ap.parse_args()
    raw = read_raw()
    runs = [analyse(r, raw.get(r["id"][:19], [])) for r in read_log() if not a.ajo or r["id"].startswith(a.ajo)]
    runs = [r for r in runs if r["kosketuksia"] > 5]
    if not runs:
        print("Ei analysoitavia ajoja (pidike_ajo.log, pidike_kosketukset.csv).")
        return
    for r in runs:
        t = r["toistot"]
        print(f"\n{r['id']}  {r['tila']}{' tappi' if r['tappi'] else ' jyrsin'}, pudotus {r['pudotus']:g}, {r['kesto_min']} min, "
              f"{r['kosketuksia']} kosketusta, {'valmis' if r['valmis'] else r['keskeytys'] or 'kesken'}")
        print(f"  toistot: {t['pisteita']} pistettä, vaihteluväli mediaani {fmt(t['vaihtelu_mediaani'])}, suurin {fmt(t['vaihtelu_max'])},"
              f" hajonta {fmt(t['hajonta'])} mm{'' if r['kelpaa'] else '  -> EI KELPAA suosituksiin (vaihtelu liian suuri)'}")
        print("  vaiheet: " + ", ".join(f"{k} {v['kosketuksia']} kpl / {v['kosketusliike_s']} s" for k, v in r["vaiheet"].items()))
        if r["verkko"]:
            ab = [abs(g["ero"]) for g in r["verkko"]]
            print(f"  verkon ennustevirhe: mediaani {q(ab, 0.5):.4f}, 95 % {q(ab, 0.95):.4f}, suurin {max(ab):.4f} mm,"
                  f" huteja {r['huteja_verkossa']}")
        for side, pts in r["reunat"].items():
            later = [abs(p["ero"]) for p in pts[1:]]
            print(f"  {side}: kohdat " + " ".join(f"{p['t']:.3f}" for p in pts)
                  + (f", ennustevirhe 2.– kohdissa mediaani {q(later, 0.5):.4f} suurin {max(later):.4f}" if later else "")
                  + (f", poikkeama suorasta {' '.join(f'{d:+.3f}' for d in r['poikkeama_suorasta'].get(side, []))}"
                     if side in r["poikkeama_suorasta"] else ""))
        if r["reunat"]:
            print(f"  haarukan levityksiä {r['levitykset']}, heikkoja kohtia reunoilla {r['heikot']}")
    ok = [r for r in runs if r["kelpaa"]]
    if not ok:
        print("\nYksikään ajo ei kelpaa suosituksiin.")
        return
    rec = recommend(ok)
    print("\nSuositukset (kelvolliset ajot: " + ", ".join(rec["ajot"]) + "):")
    for k in ("toistot", "verkko_haarukka", "reuna_haarukka"):
        if k in rec:
            print(f"  {k} = {rec[k]}   ({rec['peruste'][k]})")
        elif k in rec["peruste"]:
            print(f"  {k}: {rec['peruste'][k]}")
    if not a.ei_tallennusta:
        json.dump(rec, open(OUT, "w"), indent=1, ensure_ascii=False)
        print(f"Tallennettu {OUT}: pidike_probaus.py käyttää näitä oletuksina.")


if __name__ == "__main__":
    main()
