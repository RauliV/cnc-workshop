#!/usr/bin/env python3
"""Ajojen aikaleimat aja_nc.logista videon leikkausta varten (12.11.2026).

Tulostaa CSV:n ja Obsidian-taulukon: tiedosto, Z, syvyys, alku, loppu, kesto
ja kohta Elgato-tallenteessa (tallenne alkoi VIDEO_ALKU). Aja uudelleen aina
kun ajoja tulee lisää: python3 ajot_aikaleimat.py
"""
import re, os, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
PVM = "2026-11-12"
VIDEOT = [  # (alku, loppu, nimi): .ts-tiedoston luonti- ja viimeinen muutosaika
    ("13:34:11", "19:48:20", "V1 (13.34-19.48, Time Capsule Data/Videotallenteet/Jyrsin; 19.48-20.16 hävisi)"),
    ("20:16:19", None, "V2 (20.16-)"),
]
NOTE = os.path.expanduser(os.environ.get("PROBE_NOTES", "."))
TAPAHTUMAT = [  # käsin kirjatut, ei aja_nc.logissa
    ("12:29:28", "Koelastu F1080 osui aihioon, viimeinen tasapää poikki, USB katkesi (ennen videota)"),
    ("13:15:42", "Pallopää Ø3,175, uusi G54; askelvedot Z +1,0 -> +0,6 ilmassa"),
    ("15:00:00", "Imurin alakappale paikalleen (Z +0,3 -vedon jälkeen, aika arvio)"),
    ("17:27:00", "Rauli nosti syvyyden 0,2 mm:iin"),
    ("18:23:00", "Tauko: terä G53 Z-1, imukenkä kiristetty"),
    ("18:42:15", "0,3 mm kokeiltu: 'selvästi vähän kivulias' -> raja 0,25"),
]
log = open(os.path.join(HERE, "aja_nc.log")).read().splitlines()
runs, cur = [], None
for l in log:
    m = re.match(rf"{PVM} (\d\d:\d\d:\d\d) (\S+\.nc)", l)
    if m: cur = dict(alku=m[1], nc=m[2], z=None, loppu=None, virhe=False); runs.append(cur); continue
    if cur is None: continue
    m = re.match(r"G90 G54 G1 Z(-?[\d.]+) F50", l)
    if m: cur["z"] = float(m[1])
    if "error" in l or "VIRHE" in l: cur["virhe"] = True
    m = re.match(r"(\d\d:\d\d:\d\d) loppu", l)
    if m: cur["loppu"] = m[1]; cur = None
def t(s): return dt.datetime.fromisoformat(f"{PVM} {s}")
def vid(s):
    for a, b, nimi in reversed(VIDEOT):
        if t(s) >= t(a) and (b is None or t(s) <= t(b)):
            d = (t(s) - t(a)).total_seconds()
            return f"{nimi.split()[0]} {int(d//3600)}:{int(d%3600//60):02d}:{int(d%60):02d}"
    return "ei videolla"
rows, prev = [], None
for r in runs:
    syv = "" if prev is None or r["z"] is None else f"{prev - r['z']:.2f}"
    if r["z"] is not None and r["z"] < 0.95 and prev is not None and prev - r["z"] < 0: syv = ""
    kesto = "" if not r["loppu"] else str(t(r["loppu"]) - t(r["alku"]))[2:]
    tag = r["nc"].replace("a_koelastu_", "").replace(".nc", "")
    kuva = f"{PVM}_alukarki_{tag}_valmis.jpg"
    kuva = kuva if os.path.exists(os.path.join(NOTE, "Media", kuva)) else ""
    rows.append([r["nc"], "" if r["z"] is None else f"{r['z']:+.2f}", syv, r["alku"], r["loppu"] or "kesken",
                 kesto, vid(r["alku"]), vid(r["loppu"]) if r["loppu"] else "", "virhe" if r["virhe"] else "", kuva])
    if r["z"] is not None and r["z"] < 1.05: prev = r["z"]
H = ["tiedosto", "Z", "syvyys", "alku", "loppu", "kesto", "video alku", "video loppu", "huom", "kuva"]
csv = os.path.join(NOTE, "alukarki_ajot.csv")
open(csv, "w").write("\n".join(";".join(x) for x in [H] + rows) + "\n")
md = [f"# Alumiinikärki: ajojen aikaleimat {PVM}", "",
      f"Generoitu: `Jyrsin/probe_anturi/ajot_aikaleimat.py` ({dt.datetime.now():%H:%M}). Videokohta = tallenne + aika sen alusta. "
      "Tallenteet: " + "; ".join(n for _, _, n in VIDEOT) + ". Kopiot: Time Capsule `Data/Videotallenteet/Jyrsin/`. Linkki: [[Alumiinikärki]].", "",
      "| " + " | ".join(H) + " |", "|" + "---|" * len(H)]
md += ["| " + " | ".join(x[:-1] + ([f"![[{x[-1]}\\|160]]"] if x[-1] else [""])) + " |" for x in rows]
md += ["", "## Tapahtumat", "", "| aika | video | tapahtuma |", "|---|---|---|"]
md += [f"| {a} | {vid(a)} | {e} |" for a, e in TAPAHTUMAT]
open(os.path.join(NOTE, "Alumiinikärki - ajojen aikaleimat.md"), "w").write("\n".join(md) + "\n")
for x in rows: print(" ".join(f"{c:>10s}" for c in x[1:9]))
