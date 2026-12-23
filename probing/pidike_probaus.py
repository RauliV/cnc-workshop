#!/usr/bin/env python3
# Alu-linssin probaus pidikkeessä aina samoista konekoordinaateista.
# Sulje Candle ensin: vain yksi ohjelma voi pitää sarjaporttia. probe_ui.py:n Latta-napit ajavat tätä.
#
#   python3 pidike_probaus.py kalibroi   pidikkeen asennuksen jälkeen, mieluiten umpitangolla (--tappi D):
#                                        pintaverkko, stopparipää ja Y-reunat ylhäältä -> G58 X Y Z ja latan kulma.
#                                        Stopparin puoli: STOP_SIDE (10.11. alkaen X-). Latta jatkuu poispäin
#                                        stopparista; sen pinta on hieman pidikkeen yläpuolella. Hio paljaiksi:
#                                        pinta +-20 Y+-8, stopparipään yläreuna ja Y-reunat koko matkalta
#                                        -20…+18 (+ = kohti stopparia). Lähtöarvio linssin keskikohdalle: --xy X Y (kone),
#                                        muuten tallennettu paikka, muuten terän nykyinen paikka
#                                        (X:ssä enintään 1,5 mm ja Y:ssä 1 mm pielessä).
#   python3 pidike_probaus.py pitka      terän vaihdon jälkeen: hidas Z-haku keskeltä, tarkka kosketus, pintaverkko
#   python3 pidike_probaus.py pika       terän vaihdon jälkeen, kun latta ei ole liikkunut: vain keskikohdan Z ja kaksi
#                                        tarkistuspistettä, pinnan muoto edellisestä ajosta (noin 1 min)
#   python3 pidike_probaus.py tarkistus  latan vaihdon tai tuen tasauksen jälkeen samalla terällä: suojattu
#                                        lähestyminen, lyhyt haku, tarkka kosketus, pintaverkko, vertailu edelliseen
#
# Reunat: kosketus = terä on latan päällä. Terä siirretään pintamallin mukaan pinta+HOP:iin ja haetaan pinta-DROP:iin,
# joten huono kontakti painaa enintään DROP verran. Reuna haetaan puolitushaulla 0,01 mm:iin, XY-paikoitukset päättyvät
# +X/+Y-liikkeeseen (välys ei vaikuta). Ensimmäisen Y-kohdan jälkeen seuraavan reunan paikka ennustetaan suoralla
# aiemmista ja haku rajataan haarukkaan, jonka leveys tulee hajonnasta; huti levittää haarukkaa.
# Y-keskiviiva on reunojen puoliväli (ei riipu terän asennosta), kulma -> linssi_alu.py --rot.
# Umpitangolla ulottuma on sama joka suuntaan: se mitataan Y-reunoista latan leveydellä (--leveys, mikrometrillä)
# ja käytetään stopparipäähän. Jyrsimellä pää olettaa säteen 3.175/2 ja X-suuntaiset otsaterät.
# Pinta: GRID_X x GRID_Y -verkko keskeltä ulospäin, jokaisen pisteen haku rajataan jo mitattujen pisteiden mallista.
# Bilineaarinen sovitus -> korkeudet.txt (kulmat X+-17 Y+-6.5 latan suunnassa).
# Huti tai heikko kontakti ei keskeytä: se kirjataan ja ajo jatketaan loppuun. Lopuksi yhteenveto.
# Ensimmäinen Z-haku: jos odotettu pinta tiedetään (tallennettu tai --z), suojattu lähestyminen pinta+10 mm:iin ja
# hidas haku F_SLOW enintään 13 mm (terä 10 mm pidempi … 3 mm lyhyempi). Muuten pitkä haku terän paikalta.
# Jokainen kosketus kirjataan heti pidike_kosketukset.csv:hen. Tulokset pidike_tila.json:iin (seuraavien ajojen
# lähtöarvot) ja pidike_probaus.csv:hen. G58 asetetaan (G10 L2 P5), korkeudet.txt kirjoitetaan ja linssi_alu.py ajetaan.
# Valinnat: --tera "nimi"  --z Z (odotettu pinnan kone-Z)  --alku Z (pitkässä haussa pikaliike tähän)  --matka mm
#           --tappi D  --leveys mm  --paksuus mm  --pudotus mm (DROP)  --rot astetta (ohittaa mitatun kulman)
#           --toistot N (tarkkoja Z-kosketuksia pisteessä, yli 2: mediaani)  --kohdat N (Y-reunojen hakukohtia)
#           --tuki Z (tuen yläpinnan kone-Z tällä terällä, tasausohjelmasta)
#           --verkko-y Y (pintaverkon ja korkeudet.txt:n kulmien Y, oletus tallennettu tai 6,5; 40 mm:n latalla 15)
#           --ei-linssi (älä aja linssi_alu.py:tä; automaattisesti, jos latan leveys ei ole noin 20 mm)
import argparse, contextlib, csv, json, math, os, re, subprocess, sys, time

from probe_loki import Grbl, beep, list_ports, triple

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "pidike_tila.json")
LOG = os.path.join(HERE, "pidike_probaus.csv")
RAW = os.path.join(HERE, "pidike_kosketukset.csv")
TXT = os.path.join(HERE, "pidike_ajo.log")
PARAMS = os.path.join(HERE, "pidike_parametrit.json")     # pidike_analyysi.py:n suositukset

R = 3.175 / 2              # jyrsimen säde
STOP_GAP = 22.0            # linssin keskeltä stopparin pintaan (../latta_pidike/pidike.py)
# Stopparin puoli koneen X:ssä: +1 = stoppari X+-päässä, latta jatkuu X-:een (8.11. asti);
# -1 = pidike käännetty 180° penkissä (10.11., penkki etukulmassa), stoppari X--päässä, latta jatkuu X+:aan.
# Kaikki X-mitat linssin keskeltä (STOP_GAP, FIX_HALF, STATIONS) ovat latan suunnassa: + = kohti stopparia.
STOP_SIDE = -1
XS = "X+" if STOP_SIDE > 0 else "X-"     # stopparipään nimi tulosteissa
LATTA_W, LATTA_T = 20.0, 3.0
FIX_HALF = 34.0            # linssin keskeltä pidikkeen vapaaseen päähän (pidike_tasaus.py)
CORNERS = [(-17, -6.5), (17, -6.5), (-17, 6.5), (17, 6.5)]   # FL FR BL BR, sama järjestys kuin linssi_alu.py
SAFE = -5.0                # G53 Z, aina turvallinen
F_LONG, F_FAST, F_FINE = 60, 100, 5
F_GUARD = 150              # suojattu lähestyminen (2,5 mm/s): osuma pintaan ei paina terää lattaan
BACK, FINE = 0.08, 0.12    # tarkka kosketus: lähtökorkeus kosketuksen yllä ja haku sen lisäksi
CLEAR = 0.3                # nosto ennen tarkkaa kosketusta: Z-välys pois (0,08 suoraan ei irrottanut 8.11.)
REPEAT = 0.01              # kahden tarkan Z-kosketuksen suurin sallittu ero
CHIP = 0.03                # kulman muutos edelliseen, jonka yli epäillään lastua latan alla
GRID_X = (-17.0, -8.5, 0.0, 8.5, 17.0)
GRID_Y = (-6.5, 0.0, 6.5)
FIT_WARN = 0.02            # verkon pisteen suurin sallittu poikkeama sovituksesta
STATIONS = (-20.0, -10.0, 0.0, 10.0, 18.0)   # Y-reunojen hakukohdat X linssin keskeltä (--kohdat N: tasavälein)
HOP, DROP = 0.5, 0.15      # reunahaku: siirto pinta+HOP, haku pinta-DROP:iin
EDGE_TOL = 0.01
WIN_MIN = 0.15             # pienin reunan hakuhaarukka ennusteen ympärillä (+-)
F_SLOW = 30                # ensimmäinen haku tunnetun pinnan yläpuolelta
SLOW_ABOVE, SLOW_RANGE = 10.0, 13.0   # terä saa olla 10 mm pidempi tai 3 mm lyhyempi kuin edellisellä kerralla
SAME_ABOVE = 2.0           # sama terä kuin edellisessä ajossa: hidas haku vain 2 mm:stä
EDGE_WARN = 0.05           # reunakohdan suurin sallittu poikkeama reunan suorasta


class Stop(Exception):
    pass


class M:
    def __init__(self, port, run=""):
        self.warnings, self.misses, self.tag, self.cur, self.reps = [], [], "", [None, None, None], 2
        self.moving = False
        self.lastdir = [0, 0]        # X- ja Y-akselin viimeisin liikesuunta: +1 = välys +-kehyksessä
        self.run = run or time.strftime("%Y-%m-%d %H:%M:%S")
        new = not os.path.exists(RAW)
        self.raw = open(RAW, "a", newline="", encoding="utf-8")
        self.rw = csv.writer(self.raw)
        if new:
            self.rw.writerow(["aika", "ajo", "vaihe", "komento", "X", "Y", "Z_alku", "matka", "F", "kontakti",
                              "PRB_X", "PRB_Y", "PRB_Z"])
        self.note("ajo alkaa")
        self.g = Grbl(port)
        time.sleep(2)
        while self.g.line(0.2) is not None:
            pass
        if self.g.reset_seen:
            raise Stop("GRBL käynnistyi uudelleen portin avauksessa. Konekoordinaatit eivät ole enää samat:"
                       " aja kotiinajo ($H) Candlella ja kalibroi tai tarkista ennen probausta.")

    def note(self, text):
        self.rw.writerow([time.strftime("%H:%M:%S"), self.run, text] + [""] * 10)
        self.raw.flush()

    def log_probe(self, code, dist, feed, prb):
        f = lambda v: "" if v is None else f"{v:.4f}"
        self.rw.writerow([time.strftime("%H:%M:%S"), self.run, self.tag, code, f(self.cur[0]), f(self.cur[1]),
                          f(self.cur[2]), f"{dist:.3f}", feed, 1 if prb else 0] + [f(v) for v in (prb or [None] * 3)])
        self.raw.flush()

    def send(self, line, timeout=10, ok_alarm=False):
        self.moving = True                       # keskeytys lähettää syötönpidon vain liikkeen aikana
        try:
            out, last = self.g.cmd(line, timeout)
        finally:
            self.moving = False
        if last != "ok" and not ok_alarm:
            self.g.cmd("G90")
            raise Stop(f"{line} -> {last}" + (" (aja $X ennen jatkoa)" if last.startswith("ALARM") else ""))
        return out, last

    def mpos(self):
        prev = None                              # kaksi peräkkäistä samaa lukemaa: pudonnut numero ei mene läpi
        for _ in range(8):
            s = self.g.status()
            m = re.search(r"MPos:([^|>]+)", s)
            if not m:
                raise Stop("tilarivi ei kerro MPos-arvoa ($10=1 tarvitaan)")
            try:
                v = triple(m.group(1))
            except RuntimeError:
                time.sleep(0.05); continue
            if v == prev:
                self.cur = v
                return list(v)
            prev = v
            time.sleep(0.05)
        raise Stop(f"tilariviltä ei saatu kahta samaa lukemaa: {s}")

    @staticmethod
    def plausible(p, start, axis, dist):
        """Kosketus on liikkeen varrella: muut akselit ennallaan, liikeakseli lähtö- ja loppupisteen välissä."""
        i = "XYZ".index(axis)
        for k in range(3):
            if start[k] is None:
                continue
            if k != i and abs(p[k] - start[k]) > 0.01:
                return False
            if k == i and not (min(start[k], start[k] + dist) - 0.02 <= p[k] <= max(start[k], start[k] + dist) + 0.02):
                return False
        return True

    def last_prb(self):
        """Viimeisin kosketus GRBL:n muistista ($#), kun vastauksen PRB-rivi tuli vioittuneena."""
        for _ in range(3):
            out, _ = self.g.cmd("$#")
            for t in out:
                mm = re.match(r"\[PRB:([^:\]]+):([01])\]", t)
                if mm:
                    try:
                        return triple(mm.group(1)), mm.group(2) == "1"
                    except RuntimeError:
                        break
        raise Stop("kosketuksen tulos vioittunut eikä $# antanut ehjää PRB-riviä")

    def go(self, x=None, y=None, z=None):
        w = " ".join(f"{a}{v:.3f}" for a, v in (("X", x), ("Y", y), ("Z", z)) if v is not None)
        self.send(f"G90 G53 G0 {w}")
        self.moving = True
        try:
            self.g.wait_idle(120)
        finally:
            self.moving = False
        for i, v in enumerate((x, y, z)):
            if v is not None:
                if i < 2 and self.cur[i] is not None and abs(v - self.cur[i]) > 1e-6:
                    self.lastdir[i] = 1 if v > self.cur[i] else -1
                elif i < 2 and self.cur[i] is None:
                    self.lastdir[i] = 0
                self.cur[i] = v

    def go_pp(self, x, y):
        """XY-paikoitus, joka päättyy +X- ja +Y-liikkeeseen: välys on silloin kehyksen mukainen (todellinen = käsky).
        Esiliike 1,2 mm vain akselille, joka muuten liikkuisi negatiiviseen suuntaan tai jonka välystila ei ole +."""
        pre = []
        for i, v in enumerate((x, y)):
            c = self.cur[i]
            ok = c is not None and self.lastdir[i] == 1 and v >= c - 1e-6
            pre.append(v if ok else v - 1.2)
        if pre != [x, y]:
            self.go(*pre)
        if [self.cur[0], self.cur[1]] != [x, y]:
            self.go(x, y)
        self.lastdir = [1, 1]

    def rel(self, axis, d):
        self.send(f"G91 G0 {axis}{d:.3f}"); self.send("G90"); self.g.wait_idle()
        i = "XYZ".index(axis)
        if self.cur[i] is not None:
            self.cur[i] += d

    def probe(self, axis, dist, feed, must=True):
        """Suhteellinen G38.2/G38.3. Palauttaa kosketuksen konekoordinaatit tai None. Kirjataan heti lokiin."""
        code = "G38.2" if must else "G38.3"
        start = list(self.cur)
        self.send("G91")
        try:
            out, last = self.send(f"{code} {axis}{dist:.3f} F{feed}", timeout=abs(dist) / feed * 60 + 15, ok_alarm=True)
        finally:
            self.g.cmd("G90")
        if last.startswith("ALARM:4") and not must:
            # kosketus jo ennen liikettä (välys, lastu tai purse): kuitataan ja käsitellään hutina, liikettä ei tehty
            self.drain(); self.g.cmd("$X"); self.drain(); self.g.cmd("G90")
            self.log_probe(code, dist, feed, None)
            self.note(f"{self.tag}: ALARM:4, kontakti jo ennen liikettä")
            return None
        if last != "ok":
            raise Stop(f"{code} {axis}{dist:.3f} F{feed} -> {last}" + (" (aja $X ennen jatkoa)" if last.startswith("ALARM") else ""))
        self.g.wait_idle()
        prb = next((s for s in out if s.startswith("[PRB:")), None)
        if not prb:
            self.log_probe(code, dist, feed, None)
            raise Stop(f"ei PRB-riviä: {out}")
        hit = prb.rstrip("]").endswith(":1")
        try:
            p = triple(prb[5:].split(":")[0])
            if not re.match(r"\[PRB:[^\]]+:[01]\]$", prb) or not self.plausible(p, start, axis, dist):
                raise RuntimeError("vioittunut PRB-rivi")
        except RuntimeError:
            self.note(f"{self.tag}: vioittunut {prb!r}, luetaan $#")
            p, hit = self.last_prb()
            if not self.plausible(p, start, axis, dist):
                raise Stop(f"kosketuksen tulos {p} ei sovi liikkeeseen {axis}{dist:+.3f} kohdasta {start}")
        self.log_probe(code, dist, feed, p if hit else None)
        i = "XYZ".index(axis)
        if self.cur[i] is not None:
            self.cur[i] = p[i] if hit else self.cur[i] + dist
        if must and not hit:
            raise Stop("ei kontaktia")
        return p if hit else None

    def fine(self, z_hit, tag):
        """self.reps tarkkaa Z-kosketusta karkean kosketuksen jälkeen. Kaksi: ylempi (vähemmän painunut),
        useampi: mediaani. None, jos kosketuksia jää alle puolet (heikko kontakti)."""
        n, v = self.reps, []
        for _ in range(n):
            self.go(z=z_hit + CLEAR)                      # nosto yli välyksen, sitten alas: välys aina samaan suuntaan
            self.go(z=z_hit + BACK)                       # aina samasta korkeudesta: huti ei syvennä seuraavaa
            p = self.probe("Z", -(BACK + FINE), F_FINE, must=False)
            if p:
                v.append(p[2])
        self.go(z=z_hit + CLEAR)
        if len(v) < n:
            self.miss(f"{tag}: heikko kontakti, tarkkoja kosketuksia {len(v)}/{n}")
            if len(v) * 2 < n or not v:
                return None
        v.sort()
        z = v[-1] if len(v) <= 2 else (v[(len(v) - 1) // 2] + v[len(v) // 2]) / 2
        if v[-1] - v[0] > REPEAT:
            msg = f"{tag}: {len(v)} kosketuksen vaihteluväli {v[-1] - v[0]:.4f} ({v[0]:.4f} … {v[-1]:.4f})"
            print("  HUONO KONTAKTI " + msg + ". Hio kohta paljaaksi.")
            self.warnings.append(msg)
        return z

    def touch(self, dist, feed, tag):
        """Pakollinen Z-kosketus (keskikohta): haku, sitten kaksi tarkkaa."""
        start = self.mpos()[2]
        for k in range(3):                    # heikko kontakti: takaisin lähtökorkeuteen ja uusi yritys
            self.tag = tag + (f" uusinta {k}" if k else "")
            self.go(z=start)
            p = self.probe("Z", -dist, feed, must=False)
            if p:
                z = self.fine(p[2], tag)
                if z is not None:
                    return z
                continue
            self.go(z=start)
            raise Stop(f"{tag}: ei kosketusta {dist:g} mm:n haussa. Tarkista johto ja hauenleuka"
                       " (terä voi olla lyhyempi kuin oletettiin: anna --z tai aja pitkä haku).")
        raise Stop(f"{tag}: kosketus ei onnistu kolmella yrityksellä. Hio kohta paljaaksi.")

    def miss(self, msg):
        print("  HUTI " + msg)
        self.misses.append(msg)
        self.note("HUTI " + msg)

    def drain(self):
        time.sleep(0.3)
        while self.g.line(0.3) is not None:
            pass


def check_offsets(m):
    out, _ = m.send("$#")
    t = {k: [float(v) for v in val.split(",")] for k, val in
         (re.match(r"\[(G5\d|G92|TLO):([^\]:]+)", s).groups() for s in out if re.match(r"\[(G5\d|G92|TLO):", s))}
    if any(abs(v) > 1e-9 for v in t.get("G92", [0])) or abs(t.get("TLO", [0])[0]) > 1e-9:
        raise Stop(f"G92 tai TLO ei ole 0: G92 {t.get('G92')} TLO {t.get('TLO')}. Aja G92.1 ja G49.")
    return t


def circuit_test(m):
    """Oikosulku terän ja latan välille: G38.2 antaa ALARM:4, jos ohjain näkee kontaktin jo ennen liikettä."""
    while True:
        input("Piirin testi: oikosulje terä ja latta (paljas metalli, esim. hauenleuka suoraan terän varteen),"
              " pidä kiinni ja paina Enter… ")
        out, last = m.send("G91 G38.2 Z-0.01 F10", ok_alarm=True)
        m.drain(); m.g.cmd("$X"); m.drain(); m.g.cmd("G90")
        if last.startswith("ALARM:4"):
            break
        print(f"  Ei kontaktia ({last}). Tarkista kosketus: mustattu kuusiokoloavain tai latan oksidi ei aina johda.")
        if input("  Uudelleen Enterillä, lopetus q: ").strip().lower() == "q":
            raise Stop("piirin testi ei onnistunut")
    input("Piiri toimii. Poista oikosulku ja paina Enter… ")
    print("  piiri OK")


def lsq(rows, ys):
    """Pienimmän neliösumman ratkaisu normaaliyhtälöillä. None, jos singulaarinen."""
    n = len(rows[0])
    A = [[sum(r[i] * r[j] for r in rows) for j in range(n)] + [sum(r[i] * y for r, y in zip(rows, ys))] for i in range(n)]
    scale = max(abs(A[i][i]) for i in range(n)) or 1.0
    for c in range(n):
        p = max(range(c, n), key=lambda k: abs(A[k][c]))
        if abs(A[p][c]) < 1e-7 * scale:                   # lähes singulaarinen: liian vähän pisteitä tälle termille
            return None
        A[c], A[p] = A[p], A[c]
        for k in range(n):
            if k != c:
                f = A[k][c] / A[c][c]
                A[k] = [a - f * b for a, b in zip(A[k], A[c])]
    return [A[i][n] / A[i][i] for i in range(n)]


class Fit:
    """Sovitus termeistä terms (funktioita u, v); käyttää niin monta termiä kuin pisteet riittävät."""
    def __init__(self, pts, terms, x0=0.0, y0=0.0):
        self.x0, self.y0, self.n = x0, y0, len(pts)
        for k in range(len(terms), 0, -1):
            if len(pts) < k:
                continue
            rows = [[t(x - x0, y - y0) for t in terms[:k]] for x, y, _ in pts]
            c = lsq(rows, [z for _, _, z in pts])
            if c is not None:
                self.k, self.c, self.terms = k, c, terms[:k]
                self.res = [z - self(x, y) for x, y, z in pts]
                self.sigma = math.sqrt(sum(r * r for r in self.res) / (len(pts) - k)) if len(pts) > k else 0.0
                return
        raise Stop("sovitus ei onnistu: liian vähän pisteitä")

    def __call__(self, x, y):
        return sum(c * t(x - self.x0, y - self.y0) for c, t in zip(self.c, self.terms))


BILIN = [lambda u, v: 1.0, lambda u, v: u, lambda u, v: v, lambda u, v: u * v]
OUTLIER = 0.05             # pisteen ero sovitteesta, jonka yli se jätetään pois (kuoppa, lastu, kontakti vasta painettaessa)


def robust_fit(pts, terms, x0, y0, m=None, drop=2):
    """Sovitus, josta jätetään pois enintään drop selvästi poikkeavaa pistettä (yli OUTLIER ja yli 4 × muiden
    poikkeamien mediaani). Palauttaa sovitteen ja pois jätetyt pisteet."""
    pts, out = list(pts), []
    for _ in range(drop):
        f = Fit(pts, terms, x0, y0)
        if len(pts) <= len(terms) + 2:
            break
        r = sorted(((abs(e), i) for i, e in enumerate(f.res)), reverse=True)
        med = sorted(abs(e) for e in f.res)[len(f.res) // 2]
        if r[0][0] > OUTLIER and r[0][0] > 4 * med:
            out.append((pts[r[0][1]], f.res[r[0][1]]))
            pts.pop(r[0][1])
        else:
            break
    f = Fit(pts, terms, x0, y0)
    if m is not None:
        for (x, y, z), e in out:
            msg = (f"piste X{x - x0:+.1f} Y{y - y0:+.1f} poikkesi sovitteesta {e:+.3f} mm ja jätettiin pois"
                   " (kuoppa, lastu tai kontakti vasta painettaessa)")
            print("  HUOM: " + msg); m.warnings.append(msg)
    return f, out
LINE = [lambda u, v: 1.0, lambda u, v: u]
PLANE = BILIN[:3]


def grid(m, z0, cx, cy, rot=0.0, prior=None):
    """Pintaverkko keskeltä ulospäin latan suunnassa. Jokaisen pisteen haku rajataan ennusteesta: edellisen ajon
    pinnan muodosta (prior, siirrettynä tämän ajon keskikohtaan) tai tämän ajon jo mitatuista pisteistä.
    Kapeasta haarukasta jäänyt huti kokeillaan leveällä. Palauttaa pintamallin ja pisteet (x, y, z tai None)."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    order = sorted(((dx, dy) for dy in GRID_Y for dx in GRID_X), key=lambda p: (abs(p[1]), abs(p[0]), p))
    hits, pts = [(cx, cy, z0)], []
    for dx, dy in order:
        x, y = cx + dx * ca - dy * sa, cy + dx * sa + dy * ca
        if dx == 0 and dy == 0:
            pts.append((x, y, z0)); continue
        tag = f"verkko {dx:+.1f} {dy:+.1f}"
        if prior:
            gmin = PARAM.get("verkko_haarukka", 0.08)
            # edellisen ajon muoto + tämän ajon pisteiden keskimääräinen ero siihen (latta voi olla asettunut eri tavalla)
            shape = lambda u, v: prior(u, v) - prior(cx, cy)
            d = [zz - z0 - shape(xx, yy) for xx, yy, zz in hits]
            off = sum(d) / len(d)
            sd = (sum((e - off) ** 2 for e in d) / (len(d) - 1)) ** 0.5 if len(d) > 2 else 0.0
            pred, win, src = z0 + shape(x, y) + off, max(gmin, 3 * sd + 0.04), "edellinen"
        else:
            terms = BILIN if len(hits) >= 8 else PLANE
            f = Fit(hits, terms, cx, cy)
            pred = f(x, y)
            win, src = (0.5, "tämä") if f.n < 4 else (max(0.06, 4 * f.sigma + 0.03), "tämä")
        if abs(pred - z0) > 0.6:                           # ennuste karkaa: pinta voi poiketa keskeltä enintään 0,6 mm
            pred, win, src = z0, 0.5, "keskikohta"
        top = max(pred, z0) + (0.4 if win < 0.2 else 1.0)
        p = None
        for k, w in enumerate((win, win, 0.5) if win < 0.5 else (win, win)):   # huti: sama ja sitten leveä haarukka
            m.tag = tag + (f" uusinta ±{w:.2f}" if k else "")
            t = max(top, pred + w + 0.3)
            m.go(z=t); m.go_pp(x, y)
            p = m.probe("Z", -(t - (pred - w)), F_FAST, must=False)
            if p:
                break
        z = m.fine(p[2], tag) if p else None
        if p is None:
            m.miss(f"{tag}: ei kosketusta haarukassa {pred:.4f} ±{win:.2f}")
        if z is not None:
            hits.append((x, y, z))
            print(f"  {tag}: ennuste ({src}) {pred:.4f} ±{win:.2f} -> {z:.4f} (ero {z - pred:+.4f})")
        pts.append((x, y, z))
    m.go(z=max(z for _, _, z in hits) + 1.0)
    if len(hits) < 4:
        raise Stop(f"pintaverkossa vain {len(hits)} kosketusta")
    s, _ = robust_fit(hits, BILIN, cx, cy, m)
    res = max(abs(r) for r in s.res)
    gx = s(cx + 17 * ca, cy + 17 * sa) - s(cx - 17 * ca, cy - 17 * sa)
    gy = s(cx - 6.5 * sa, cy + 6.5 * ca) - s(cx + 6.5 * sa, cy - 6.5 * ca)
    print(f"  pinta: kallistus X {gx:+.4f} / 34 mm, Y {gy:+.4f} / 13 mm, suurin poikkeama sovituksesta {res:.4f}"
          f" ({len(hits)}/{len(order)} pistettä)")
    if res > FIT_WARN:
        worst = sorted(zip(s.res, hits), key=lambda t: -abs(t[0]))[:3]
        msg = (f"pinta poikkeaa sovituksesta {res:.3f} mm: latta käyrä, lastu alla tai huono kontakti. Suurimmat: "
               + ", ".join(f"X{x - cx:+.1f} Y{y - cy:+.1f} {r:+.3f}" for r, (x, y, _) in worst)
               + " (yksi selvästi muita syvempi piste = kontakti vasta painettaessa: hio kohta)")
        print("  HUOM: " + msg); m.warnings.append(msg)
    return s, pts


def over(m, surf, x, y, drop, tag):
    """Onko terä latan päällä kohdassa x, y. Huti kokeillaan kerran uudelleen (heikko kontakti)."""
    zs = surf(x, y)
    for k in range(2):
        m.tag = tag + (" uusinta" if k else "")
        m.go(z=zs + HOP); m.go_pp(x, y)
        if m.probe("Z", -(HOP + drop), F_FAST, must=False):
            m.go(z=zs + HOP)
            return True
    return False


SCAN = (0.03, 0.1, 0.3, 1.0)   # löydetyn reunan takaa tarkistettavat kohdat: kosketus = heikko kohta, ei reuna


def find_edge(m, surf, axis, fixed, inside, outside, drop, tag, widen=4):
    """Puolitushaku haarukassa inside (latan päällä) .. outside (ei). Huti levittää haarukkaa. Löydetyn reunan
    takaa kokeillaan SCAN-kohdat: jos niissä on kosketus, sisempi 'reuna' oli heikko kohta ja haku jatkuu ulompaa.
    Palauttaa terän keskikohdan, jossa kosketus loppuu, tai None."""
    pos = (lambda v: (v, fixed)) if axis == "X" else (lambda v: (fixed, v))
    d = 1 if outside > inside else -1
    w = abs(outside - inside) / 2
    a_in = None
    for k in range(widen + 1):
        if a_in is not True:
            a_in = over(m, surf, *pos(inside), drop, f"{tag} sisä")
        a_out = a_in and over(m, surf, *pos(outside), drop, f"{tag} ulko")
        if a_in and not a_out:
            break
        if k == widen:
            m.miss(f"{tag}: reunaa ei löytynyt ({'sisäpuolella ei kosketusta' if not a_in else 'ulkopuolella kosketus'})")
            return None
        if not a_in:
            inside -= d * w
        else:
            inside, outside = outside, outside + d * w     # ulkoraja oli latan päällä: siitä tulee uusi sisäraja
        w *= 2
        print(f"  {tag}: haarukka levitetään {inside:.3f} … {outside:.3f}")
    for rnd in range(4):
        while abs(outside - inside) > EDGE_TOL:
            mid = (inside + outside) / 2
            if over(m, surf, *pos(mid), drop, tag):
                inside = mid
            else:
                outside = mid
        t = (inside + outside) / 2
        far = None
        for s in SCAN:
            if over(m, surf, *pos(t + d * s), drop, f"{tag} takaa {s:g}"):
                far = t + d * s
        if far is None:
            break
        print(f"  {tag}: kosketus reunan {t:.4f} takana kohdassa {far:.4f}: heikko kohta, haetaan ulompaa")
        m.note(f"{tag}: heikko kohta {t:.4f}, kosketus {far:.4f}")
        inside, outside = far, far + d * 1.0
        if over(m, surf, *pos(outside), drop, f"{tag} ulko"):
            m.miss(f"{tag}: reuna ei rajaudu (kosketus vielä {outside:.3f})")
            return None
    else:
        m.miss(f"{tag}: heikkoja kohtia liikaa, reunaa ei saatu rajattua")
        return None
    if not over(m, surf, *pos(t - d * 0.03), drop, f"{tag} varmistus"):
        m.miss(f"{tag}: varmistus 0,03 sisäpuolelta ilman kosketusta (heikko kohta reunassa)")
    return t


def outer_line(pts, side):
    """Edellisen ajon reunakohtien ulkoverho: pisin suora kahden kohdan kautta, jonka ulkopuolelle ei jää kohtia
    (heikko kontakti siirtää rajaa vain sisäänpäin). Palauttaa funktion x -> y tai None."""
    best = None
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            (x1, y1), (x2, y2) = pts[i], pts[j]
            if abs(x2 - x1) < 1e-6:
                continue
            k = (y2 - y1) / (x2 - x1)
            if all(side * (y - (y1 + k * (x - x1))) <= 0.02 for x, y in pts) and (best is None or x2 - x1 > best[0]):
                best = (x2 - x1, x1, y1, k)
    return (lambda x, b=best: b[2] + b[3] * (x - b[1])) if best else None


def edge_series(m, surf, cx, side, est, width, r, drop, stations=STATIONS, prior=None, shift=0.0):
    """Y-reuna kohdissa stations. side -1 = Y- -reuna, +1 = Y+. Ensimmäinen kohta: edellisen ajon reunasta
    (prior, siirrettynä terän ulottuman erolla shift) ±0,4, muuten nimellisestä leveydestä. Seuraavat: suora
    tämän ajon kohdista. Lopuksi jokaisen kohdan poikkeama suorasta, yli EDGE_WARN = varoitus."""
    found = []
    for dx in stations:
        x = cx + dx
        tag = f"Y{'+' if side > 0 else '-'} X{dx:+.0f}"
        if not found and prior:
            pred, win = prior(x) + side * shift, max(0.4, PARAM.get("reuna_haarukka", 0))
        elif not found:
            pred, win = est + side * (width / 2 + 0.7 * r), 1.3 + 0.5 * r
        else:
            f = Fit([(fx, 0.0, fy) for fx, fy in found], LINE, cx)
            pred = f(x, 0.0)
            wmin = PARAM.get("reuna_haarukka", WIN_MIN)
            win = wmin if f.n < 3 else max(wmin, 4 * f.sigma + 0.05)
        t = find_edge(m, surf, "Y", x, pred - side * win, pred + side * win, drop, tag)
        if t is None:
            continue
        found.append((x, t))
        slope = ""
        if len(found) >= 2:
            fl = Fit([(fx, 0.0, fy) for fx, fy in found], LINE, cx)
            slope = f", suunta {fl.c[1] * 1000:+.2f} µm/mm"
        print(f"  {tag}: ennuste {pred:.4f} ±{win:.2f} -> {t:.4f} (ero {t - pred:+.4f}){slope}")
    if len(found) >= 3:
        f = Fit([(fx, 0.0, fy) for fx, fy in found], LINE, cx)
        bad = [(fx, fy - f(fx, 0)) for fx, fy in found if abs(fy - f(fx, 0)) > EDGE_WARN]
        if bad:
            msg = (f"Y{'+' if side > 0 else '-'}-reuna ei ole suora: " + ", ".join(f"X{fx - cx:+.0f} {d:+.3f}" for fx, d in bad)
                   + " mm suorasta (heikko kontakti tai pyöristynyt reuna; sisäänpäin = "
                   + ("−" if side > 0 else "+") + ")")
            print("  HUOM: " + msg); m.warnings.append(msg)
    return found


def locate(m, surf, est, width, pin, drop, stations=STATIONS, prev=None, x_saved=False):
    """Kalibrointi: stopparipää ja Y-reunat ylhäältä. Palauttaa (cx, cy, rot) ja mittaustiedot, tai (None, tiedot).
    prev = edellisen kalibroinnin reunatiedot: haarukat rajataan niistä, ulottuman muutos huomioiden."""
    ex, ey = est
    r = pin / 2 if pin else R
    prev = prev if prev and prev.get("face") is not None else None
    shift = (r - prev["reach"]) if prev else 0.0       # odotettu ulottuman muutos edelliseen ajoon
    if not pin:
        input("Käännä terää käsin niin, että otsan kaksi terää ovat X-suuntaiset (kärjet kohti +X ja -X),"
              " ja paina Enter… ")
    S = STOP_SIDE                                       # + = kohti stopparia koneen X:ssä
    if x_saved:
        # Pää edellisestä tappiajosta: stoppari voi olla tuen tasauksen jälkeen latan pinnan tasalla, jolloin
        # tappi painuisi siihen (muovi ei johda). Latta painuu samaa stopparin pintaa vasten, joten xt (tapin
        # keskikohta, jossa kosketus loppui) on sama; pää lasketaan tämän ajon ulottumalla.
        if not (prev and prev.get("xt") and prev.get("tappi")):
            raise Stop(f"{XS}-pää tallennetusta vaatii edellisen tappiajon (reunat.xt): aja ilman tätä valintaa")
        xt = prev["xt"]
        print(f"  {XS}-haku tallennetusta tappiajosta: {xt:.4f} (ei probata stopparin yli)")
    elif prev:
        xp = prev["face"] + S * (r if pin else R)       # edellinen pää + tämän terän ulottuma
        print(f"  lähtöarvot edellisestä ajosta: {XS}-pää {prev['face']:.3f}, ulottuman muutos {shift:+.3f}")
        xt = find_edge(m, surf, "X", ey, xp - S * 0.5, xp + S * 0.5, drop, f"{XS}-pää")
    else:
        f0 = ex + S * STOP_GAP
        xt = find_edge(m, surf, "X", ey, f0 - S * 2.0, f0 + S * (r + 1.7), drop, f"{XS}-pää")
    cx_nom = xt - S * (r + STOP_GAP) if xt is not None else ex
    if xt is not None:
        print(f"  {XS}-haku {xt:.4f}")
    pl = outer_line([tuple(p) for p in prev["alareuna"]], -1) if prev and len(prev.get("alareuna", [])) >= 2 else None
    ph = outer_line([tuple(p) for p in prev["ylareuna"]], +1) if prev and len(prev.get("ylareuna", [])) >= 2 else None
    lo = edge_series(m, surf, cx_nom, -1, ey, width, r, drop, stations, pl, shift)
    hi = edge_series(m, surf, cx_nom, +1, ey, width, r, drop, stations, ph, shift)
    info = dict(xt=xt, leveys=width, tappi=pin or 0.0, alareuna=lo, ylareuna=hi)
    if len(lo) < 2 or len(hi) < 2 or xt is None:
        return None, info
    fl = Fit([(x, 0.0, y) for x, y in lo], LINE, cx_nom)
    fh = Fit([(x, 0.0, y) for x, y in hi], LINE, cx_nom)
    pairs = [(x, fh(x, 0) - fl(x, 0)) for x in sorted({x for x, _ in lo + hi})]
    reach = (sum(w for _, w in pairs) / len(pairs) - width) / 2
    if pin:
        face = xt - S * reach
        if abs(reach - r) > 0.05:
            print("  HUOM: ulottuma poikkeaa tangon säteestä yli 0,05: tangon pää viistetty, reunassa purse"
                  " tai leveys väärä (mittaa leveys mikrometrillä).")
    else:
        face = xt - S * R
    cx = face - S * STOP_GAP
    cy = (fl(cx, 0) + fh(cx, 0)) / 2
    slope = (fl.c[1] + fh.c[1]) / 2
    rot = math.degrees(math.atan(slope))
    print(f"  {XS}-pää {face:.4f}, ulottuma {reach:.4f} (nimellinen {r:.4f})")
    print(f"  keskiviiva Y {cy:.4f} kohdassa X {cx:.4f}, kulma {rot:+.4f}° ({slope * 1000:+.2f} µm/mm)")
    print("  leveys kohdissa: " + "  ".join(f"X{x - cx:+.0f}: {w - 2 * reach:.4f}" for x, w in pairs)
          + ("" if pin else " (jyrsimellä ulottuma oletettu, vain vertailuun)"))
    info.update(face=face, reach=reach, rot=rot, sivut=[[x, w - 2 * reach] for x, w in pairs])
    return (cx, cy, rot), info


def approach(m, z_exp, above=SLOW_ABOVE, below=3.0):
    """Ensimmäinen kosketus keskellä. Tunnettu pinta: suojattu lähestyminen pinta+above:en, hidas haku
    enintään above + below (terä above pidempi … below lyhyempi)."""
    SLOW_ABOVE, SLOW_RANGE = above, above + below
    m.tag = "lähestyminen"
    down = m.mpos()[2] - (z_exp + SLOW_ABOVE)
    early = m.probe("Z", -down, F_GUARD, must=False) if down > 0.01 else None
    if early:
        # pinta löytyi jo suojatussa lähestymisessä: terä on pidempi kuin oletettiin. Pinnan paikka tiedetään nyt,
        # joten jatketaan siitä: nosto 1 mm ja hidas haku 1,5 mm.
        print(f"  kosketus jo suojatussa lähestymisessä Z {early[2]:.3f}: terä on {early[2] - z_exp:+.3f} mm"
              f" odotettua pidempi, haetaan pinta siitä")
        m.note(f"suojattu lähestyminen osui Z {early[2]:.4f}, odotettu {z_exp:.4f}")
        m.go(z=early[2] + 1.0)
        return m.touch(1.5, F_SLOW, "keskikohta")
    print(f"  hidas haku pinta+{SLOW_ABOVE:g} mm:stä enintään {SLOW_RANGE:g} mm, F{F_SLOW}")
    return m.touch(SLOW_RANGE, F_SLOW, "keskikohta")


QUICK_CHECK = ((-17.0, 0.0), (17.0, 0.0))   # pikatilan tarkistuspisteet linssin keskeltä
QUICK_WARN = 0.02          # tarkistuspisteen suurin sallittu ero edellisen ajon muodosta


def quick(m, zc, cx, cy, rot, prior):
    """Pikatila terän vaihdon jälkeen: pinnan muoto edellisestä ajosta siirrettynä tämän ajon keskikohdan Z:aan,
    kaksi tarkistuspistettä. Palauttaa pintamallin ja siirretyt verkon pisteet."""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    shape = lambda x, y: prior(x, y) - prior(cx, cy)
    surf = lambda x, y: zc + shape(x, y)
    offs = [("keskikohta", zc - prior(cx, cy))]          # tämän ajon pinta - edellisen ajon muoto, joka pisteessä
    for dx, dy in QUICK_CHECK:
        x, y = cx + dx * ca - dy * sa, cy + dx * sa + dy * ca
        tag = f"tarkistus {dx:+.1f} {dy:+.1f}"
        pred, p = surf(x, y), None
        for k, w in enumerate((0.08, 0.08, 0.5)):
            m.tag = tag + (f" uusinta ±{w:.2f}" if k else "")
            t = pred + w + 0.3
            m.go(z=t); m.go_pp(x, y)
            p = m.probe("Z", -(t - (pred - w)), F_FAST, must=False)
            if p:
                break
        z = m.fine(p[2], tag) if p else None
        if z is None:
            m.miss(f"{tag}: ei kosketusta"); continue
        d = z - pred
        print(f"  {tag}: ennuste (edellinen muoto) {pred:.4f} -> {z:.4f} (ero {d:+.4f})")
        offs.append((tag, z - prior(x, y)))
    m.go(z=zc + 1.0)
    # siirtymä = mediaani: yksi kuoppa tai huono kontakti (esim. keskikohta) ei siirrä Z0:aa
    vals = sorted(o for _, o in offs)
    delta = vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2
    for name, o in offs:
        if abs(o - delta) > QUICK_WARN:
            msg = (f"{name} poikkeaa muista {o - delta:+.3f} mm (kuoppa, lastu tai huono kontakti; jos useampi poikkeaa,"
                   " latta on liikkunut: aja pitka)")
            print("  HUOM: " + msg); m.warnings.append(msg)
    surf = lambda x, y: prior(x, y) + delta
    print(f"  siirtymä mediaanina {len(offs)} pisteestä: " + ", ".join(f"{n} {o:+.4f}" for n, o in offs))
    return surf, delta


def corner_heights(surf, cx, cy, zc, rot):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return [surf(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca) - zc for dx, dy in CORNERS]


class Tee:
    """Kaikki tulosteet myös ajolokiin aikaleiman kanssa."""
    def __init__(self, out, f):
        self.out, self.f, self.bol = out, f, True

    def write(self, s):
        self.out.write(s)
        for part in s.splitlines(True):
            if self.bol and part.strip():
                self.f.write(time.strftime("%H:%M:%S  "))
            self.f.write(part)
            self.bol = part.endswith("\n")
        self.f.flush()

    def flush(self):
        self.out.flush(); self.f.flush()


def log_everything():
    f = open(TXT, "a", encoding="utf-8")
    f.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')}  {' '.join(sys.argv)}\n")
    sys.stdout = Tee(sys.stdout, f)
    sys.stderr = Tee(sys.stderr, f)
    raw_input = input

    def logged_input(prompt=""):
        sys.stdout.write(prompt); sys.stdout.flush()
        ans = sys.stdin.readline()
        if not ans:
            raise EOFError
        f.write(f"[vastaus: {ans.rstrip() or 'Enter'}]\n"); f.flush()
        if not sys.stdin.isatty():          # putken kautta (probe_ui): kehoterivi päätetään, ettei se jää auki
            sys.stdout.out.write("\n"); sys.stdout.out.flush()
        sys.stdout.bol = True
        return ans.rstrip("\n")
    import builtins
    builtins.input = logged_input
    return raw_input


PARAM = {}


def main():
    global PARAM
    with contextlib.suppress(OSError, ValueError):
        PARAM = json.load(open(PARAMS))
    import signal
    signal.signal(signal.SIGINT, signal.default_int_handler)   # probe_ui:n Keskeytä toimii, vaikka SIGINT olisi peritty ohitettuna
    log_everything()
    ap = argparse.ArgumentParser()
    ap.add_argument("tila", choices=["kalibroi", "pitka", "tarkistus", "pika"])
    ap.add_argument("--port"); ap.add_argument("--tera", default="")
    ap.add_argument("--alku", type=float, help="pitkä haku: pikaliike tähän G53 Z:aan ennen hakua")
    ap.add_argument("--matka", type=float, default=45.0, help="pitkän haun enimmäismatka, mm")
    ap.add_argument("--paksuus", type=float); ap.add_argument("--tuki", type=float)
    ap.add_argument("--z", type=float, help="odotettu pinnan kone-Z keskellä (oletus: tallennettu)")
    ap.add_argument("--tappi", type=float, help="kalibroi umpitangolla: tangon halkaisija, mm")
    ap.add_argument("--leveys", type=float, help=f"latan mitattu leveys (oletus: tallennettu, muuten {LATTA_W:g})")
    ap.add_argument("--pudotus", type=float, default=DROP, help="reunahaun syvyys pinnan alle, mm")
    ap.add_argument("--toistot", type=int, help="tarkkoja Z-kosketuksia pistettä kohden (yli 2: mediaani; oletus analyysista tai 3)")
    ap.add_argument("--kohdat", type=int, default=len(STATIONS), help="Y-reunojen hakukohtia -20…+18 kohti stopparia")
    ap.add_argument("--pituusero", type=float, help="terän pituus on voinut muuttua enintään näin paljon (mm): hidas haku ±tämä")
    ap.add_argument("--x-tallennettu", action="store_true", help="stopparipää edellisestä tappiajosta, ei probata (stoppari latan tasalla)")
    ap.add_argument("--ei-edellista", action="store_true", help="älä käytä edellisen ajon tuloksia lähtöarvoina")
    ap.add_argument("--rot", type=float, help="latan kulma linssi_alu.py:lle (oletus: mitattu/tallennettu)")
    ap.add_argument("--verkko-y", type=float, help="pintaverkon Y +-tämä (oletus: tallennettu, muuten 6,5)")
    ap.add_argument("--ei-linssi", action="store_true", help="älä aja linssi_alu.py:tä (oletus: ajetaan vain 20 mm:n latalle)")
    ap.add_argument("--xy", type=float, nargs=2, metavar=("X", "Y"),
                    help="kalibroi: linssin keskikohdan arvio konekoordinaatteina (oletus: tallennettu, muuten terän paikka)")
    a = ap.parse_args()
    st = json.load(open(STATE)) if os.path.exists(STATE) else {}
    global GRID_Y, CORNERS
    vy = a.verkko_y if a.verkko_y is not None else st.get("verkko_y", GRID_Y[-1])
    GRID_Y = (-vy, 0.0, vy)
    CORNERS = [(-17, -vy), (17, -vy), (-17, vy), (17, vy)]
    print(f"  pintaverkko X {GRID_X[0]:g}…{GRID_X[-1]:g}, Y {-vy:g}…{vy:g}")
    if st and st.get("stoppari", "X+") != XS:
        sys.exit(f"pidike_tila.json on tehty stopparilla {st.get('stoppari', 'X+')}-päässä, nyt STOP_SIDE = {XS}."
                 " Pidike on siirtynyt: siirrä pidike_tila.json talteen ja aja kalibroi --xy X Y.")
    if a.tila != "kalibroi" and "xy" not in st:
        sys.exit("XY puuttuu: aja ensin kalibroi")
    if a.tila == "tarkistus" and "zc" not in st:
        sys.exit("Edellistä keskikohdan Z:aa ei ole: aja pitka")
    if a.tila == "tarkistus":
        ans = input(f"Sama terä kuin edellisessä probauksessa ({st.get('tera') or 'nimetön'}, {st.get('aika')})? k/e: ")
        if ans.strip().lower() != "k":
            sys.exit("Aja pitka.")
    port = a.port or next((p for p in list_ports() if "usb" in p.lower() or "COM" in p), None)
    if not port:
        sys.exit("Sarjaporttia ei löytynyt. Onko kone kiinni ja Candle suljettu?")
    rot = a.rot if a.rot is not None else st.get("rot", 0.0)
    tera_now = (f"tappi {a.tappi:g}" if a.tila == "kalibroi" and a.tappi else a.tera) or st.get("tera", "")
    info, located, m = {}, True, None
    try:
        m = M(port, f"{time.strftime('%Y-%m-%d %H:%M:%S')} {a.tila}")
        m.reps = max(2, min(a.toistot or PARAM.get("toistot", 3), 15))
        if PARAM:
            print(f"  hakuparametrit analyysista ({len(PARAM.get('ajot', []))} ajoa): toistot {m.reps}"
                  + "".join(f", {k} {PARAM[k]}" for k in ("verkko_haarukka", "reuna_haarukka") if k in PARAM))
        kn = max(2, min(a.kohdat, 20))
        stations = tuple(STOP_SIDE * (STATIONS[0] + (STATIONS[-1] - STATIONS[0]) * i / (kn - 1)) for i in range(kn))
        stt = m.g.status()
        if stt.startswith("<Hold:0"):
            if input("Kone on syötönpidossa (Hold), luultavasti edellisen keskeytyksen jäljiltä. Jatketaanko (~)?"
                     " Mahdollinen keskeytetty liike ajetaan loppuun. k/e: ").strip().lower() != "k":
                raise Stop("kone jäi Hold-tilaan; jatka UI:n Jatka-napilla, kun on turvallista")
            m.g.write(b"~"); m.g.wait_idle(60); stt = m.g.status()
        if not stt.startswith("<Idle"):
            raise Stop(f"kone ei ole Idle-tilassa: {stt}")
        check_offsets(m)
        m.send("G21"); m.send("G90"); m.send("M5")
        circuit_test(m)
        m.go(z=SAFE)
        if a.tila == "kalibroi":
            if a.xy:
                cx, cy, src = a.xy[0], a.xy[1], "annettu"
            elif "xy" in st:
                cx, cy, src = st["xy"][0], st["xy"][1], "tallennettu"
            else:
                (cx, cy), src = m.mpos()[:2], "terän paikka"
            print(f"  arvio ({src}): X{cx:.3f} Y{cy:.3f}")
            if src == "terän paikka" and input(f"Tallennettua paikkaa ei ole. Onko terä nyt latan keskikohdan päällä"
                                               f" (X{cx:.3f} Y{cy:.3f}, X:ssä ±1,5 ja Y:ssä ±1 mm)? k/e: ").strip().lower() != "k":
                raise Stop("aja terä latan keskikohdan päälle tai anna arvio --xy X Y")
        else:
            cx, cy = st["xy"]
        m.go_pp(cx, cy)
        z_exp = None
        if a.tila == "tarkistus":
            exp = st["zc"]
            m.tag = "lähestyminen"
            early = m.probe("Z", -(SAFE - (exp + 5.0)), F_GUARD, must=False)
            if early:
                m.go(z=SAFE)
                raise Stop(f"kosketus {early[2] - exp:.1f} mm odotettua ylempänä: terä on pidempi kuin edellisellä"
                           " kerralla. Aja pitka.")
            m.tag = "keskikohta"
            first = m.probe("Z", -5.3, F_FAST, must=False)        # enintään 0,3 mm odotetun pinnan alle
            if not first:
                raise Stop("ei kontaktia 0,3 mm:n sisällä odotetusta pinnasta: latta puuttuu, johto irti tai terä vaihtunut")
            zc = m.fine(first[2], "keskikohta")
            if zc is None:
                raise Stop("keskikohta: tarkka kosketus ei onnistu")
        else:
            hist = st.get("terat", {})
            known = hist.get(tera_now) if tera_now else None
            z_exp = a.z if a.z is not None else (known or {}).get("zc", st.get("zc"))
            if z_exp is not None and a.alku is None:
                same = (a.tila == "kalibroi" and not a.ei_edellista and a.z is None and st.get("tera") == tera_now
                        and known is not None)          # pika ja pitka = terä vaihdettu: ei koskaan samaa
                if a.pituusero is not None:
                    above, below = a.pituusero + 0.5, a.pituusero + 0.5
                    why = f"pituusero enintään {a.pituusero:g} mm"
                elif same:
                    above, below, why = SAME_ABOVE, 3.0, "sama terä kuin edellisessä ajossa"
                else:
                    above, below, why = SLOW_ABOVE, 3.0, "terä vaihtunut tai kiinnitetty uudelleen"
                src = "annettu" if a.z is not None else (f"{tera_now} {known.get('aika', '')}" if known else "edellinen ajo")
                print(f"  odotettu pinta {z_exp:.4f} ({src}); {why}")
                zc = approach(m, z_exp, above, below)
            else:
                if a.alku is not None:
                    m.go(z=a.alku)
                if input(f"Pinnan korkeutta ei tiedetä: pitkä haku alaspäin enintään {a.matka:g} mm kohdassa"
                         f" X{cx:.3f} Y{cy:.3f}. Onko terän alla latta? k/e: ").strip().lower() != "k":
                    raise Stop("anna odotettu pinta --z tai aja terä latan päälle")
                print(f"  pitkä haku enintään {a.matka} mm, F{F_LONG}")
                zc = m.touch(a.matka, F_LONG, "keskikohta")
        print(f"  pinta Z {zc:.4f} (kone)" + (f", odotettu {z_exp:.3f}, ero {zc - z_exp:+.3f}" if z_exp is not None else ""))
        prior = None
        if not a.ei_edellista and st.get("verkko"):
            with contextlib.suppress(Stop, TypeError, ValueError):
                prior, _ = robust_fit([tuple(p) for p in st["verkko"] if p[2] is not None], BILIN, *st["xy"])
        if prior:
            print("  pinnan ennuste edellisestä ajosta (" + st.get("aika", "?") + ")")
        if a.tila == "pika":
            if not prior:
                raise Stop("pikatila tarvitsee edellisen ajon pintaverkon: aja pitka")
            surf, delta = quick(m, zc, cx, cy, rot, prior)
            pts = [(x, y, None if z is None else z + delta) for x, y, z in st["verkko"]]
            print(f"  terän vaihto: pinta siirtyi {delta:+.4f} mm edellisen terän kehyksestä")
        else:
            surf, pts = grid(m, zc, cx, cy, rot, prior)
        if a.tila == "kalibroi":
            width = a.leveys or st.get("reunat", {}).get("leveys") or LATTA_W
            res, info = locate(m, surf, (cx, cy), width, a.tappi, a.pudotus, stations,
                               st.get("reunat") if (a.x_tallennettu or not a.ei_edellista) else None,
                               a.x_tallennettu)
            if res is None:
                located = False
            else:
                cx, cy, rot_m = res
                if a.rot is None:
                    rot = rot_m
                m.go(z=surf(cx, cy) + 1.0); m.go_pp(cx, cy)
                zc = m.touch(1.5, F_FAST, "keskikohta uusi")
        # G58 Z sovitteesta: kaikki verkon pisteet keskiarvoistavat kohinan ja hiontajäljet. Kosketus on tarkistus.
        zf = surf(cx, cy)
        print(f"  keskikohta: kosketus {zc:.4f}, sovite {zf:.4f} (ero {zc - zf:+.4f})")
        if abs(zc - zf) > FIT_WARN:
            msg = f"keskikohdan kosketus poikkeaa sovitteesta {zc - zf:+.3f} mm: lastu, kuoppa tai huono kontakti"
            print("  HUOM: " + msg); m.warnings.append(msg)
        zc = zf
        m.go(z=SAFE)
        if not located:
            raise Stop(f"{XS}-pää tai Y-reunat jäivät mittaamatta (katso hudit yllä). G58:aa ei asetettu.")
        h = corner_heights(surf, cx, cy, zc, rot)
        # paksuus: tuen pinta on kiinteä, joten latan pinnan muutos = paksuuden muutos
        tuki = a.tuki if a.tuki is not None else st.get("tuki")
        if a.paksuus is not None:
            tuki = zc - a.paksuus                    # tuen Z tämän terän kehyksessä
        elif a.tila in ("pitka", "pika") and "T" in st:
            if input("Onko latta sama kuin ennen terän vaihtoa? k/e: ").strip().lower() == "k":
                tuki = zc - st["T"]                  # tuen Z uuden terän kehyksessä
            else:
                tuki = None
        T = a.paksuus if a.paksuus is not None else (zc - tuki if tuki is not None else None)
        m.send(f"G10 L2 P5 X{cx:.3f} Y{cy:.3f} Z{zc:.3f}")
        m.send("G58")
        m.note(f"G58 X{cx:.4f} Y{cy:.4f} Z{zc:.4f} rot {rot:.4f}")
        beep()
    except Stop as e:
        beep(False)
        if m:
            for s in m.misses:
                print("HUTI: " + s)
            m.note(f"KESKEYTETTY: {e}")
            try:
                m.g.cmd("G90"); m.go(z=SAFE)
            except Exception:
                pass
        print(f"KESKEYTETTY: {e}\nKaikki kosketukset: {RAW}, ajoloki: {TXT}")
        sys.exit(1)
    except OSError as e:
        beep(False)
        print(f"KESKEYTETTY: sarjayhteys katkesi ({e}). USB irti, ohjain sammui tai hätäseis."
              f" Tarkista kone ja sijainti (kotiinajo, jos ohjain käynnistyi uudelleen).\nKaikki kosketukset: {RAW}")
        if m:
            with contextlib.suppress(Exception):
                m.note(f"KESKEYTETTY: sarjayhteys katkesi {e}")
        sys.exit(1)
    except (RuntimeError, KeyboardInterrupt, EOFError) as e:
        beep(False)
        if m:
            if isinstance(e, KeyboardInterrupt) and getattr(m, "moving", False):
                try:
                    m.g.write(b"!")                  # syötönpito vain, jos kone oli liikkeessä; jatko Jatka-napilla (~)
                    print("Kone pysäytettiin syötönpitoon (Hold). Jatka (~) ajaa keskeytetyn liikkeen loppuun.")
                except Exception:
                    pass
            m.note(f"KESKEYTETTY: {e!r}")
        print(f"KESKEYTETTY: {e!r}\nKaikki kosketukset: {RAW}, ajoloki: {TXT}")
        sys.exit(1)

    print(f"\nG58 = X{cx:.4f} Y{cy:.4f} Z{zc:.4f} (kone), latan kulma {rot:+.4f}°")
    for w in m.warnings:
        print("HUOM: " + w)
    for s in m.misses:
        print("HUTI: " + s)
    print("Kulmat keskeen nähden (FL FR BL BR, sovitus): " + " ".join(f"{v:+.4f}" for v in h))
    prev = st.get("kulmat")
    if a.tila == "tarkistus":
        print(f"Pinta {zc - st['zc']:+.4f} mm edelliseen lattaan nähden")
        if prev:
            d = [x - y for x, y in zip(h, prev)]
            print("Kulmien muutos: " + " ".join(f"{v:+.4f}" for v in d))
            if max(abs(v) for v in d) > CHIP:
                print(f"HUOM: kulma muuttui yli {CHIP} mm. Lastu latan alla tai latta käyrä: tarkista ennen ajoa.")
    if T is not None:
        print(f"Latan paksuus {T:.4f} mm")
    else:
        print("Latan paksuus tuntematon: linssi_alu.py käyttää 3,0 mm, ellei --paksuus anneta")
    r4 = lambda v: None if v is None else round(v, 4)
    deep = lambda v: [deep(x) for x in v] if isinstance(v, (list, tuple)) else (r4(v) if isinstance(v, float) else v)
    tera = tera_now
    st.update(xy=[r4(cx), r4(cy)], zc=r4(zc), rot=r4(rot), kulmat=deep(h), verkko=deep(pts),
              hudit=m.misses, huomiot=m.warnings, tera=tera, aika=time.strftime("%Y-%m-%d %H:%M"), stoppari=XS,
              verkko_y=r4(float(vy)))
    if a.tila == "kalibroi":
        st["reunat"] = {k: deep(v) for k, v in info.items()}
    if tera:
        st.setdefault("terat", {})[tera] = {"zc": r4(zc), "aika": st["aika"]}   # terän oma pinnan Z seuraavaa ajoa varten
    if tuki is not None: st["tuki"] = r4(tuki)
    if T is not None: st["T"] = r4(T)
    json.dump(st, open(STATE, "w"), indent=1)
    open(os.path.join(HERE, "korkeudet.txt"), "w").write(" ".join(f"{v:.4f}" for v in h) + "\n")
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new: w.writerow(["aika", "tila", "tera", "G58X", "G58Y", "G58Z", "kulma", "FL", "FR", "BL", "BR", "paksuus",
                            "X+pää", "ulottuma", "hudit", "verkko"])
        e = info if a.tila == "kalibroi" else {}
        w.writerow([st["aika"], a.tila, st["tera"], f"{cx:.4f}", f"{cy:.4f}", f"{zc:.4f}", f"{rot:.4f}"]
                   + [f"{v:.4f}" for v in h] + [f"{T:.4f}" if T is not None else ""]
                   + [f"{e[k]:.4f}" if e.get(k) is not None else "" for k in ("face", "reach")]
                   + [len(m.misses), " ".join("-" if z is None else f"{z:.4f}" for _, _, z in pts)])
    w_now = a.leveys or st.get("reunat", {}).get("leveys") or LATTA_W
    lens = not a.ei_linssi and abs(w_now - LATTA_W) < 0.5
    if lens:
        r = subprocess.run([sys.executable, os.path.join(HERE, "linssi_alu.py"), f"{T if T is not None else LATTA_T:.3f}",
                            f"{rot:.4f}"], cwd=HERE, capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip())
    else:
        print(f"linssi_alu.py jätetty ajamatta (leveys {w_now:g} mm{', --ei-linssi' if a.ei_linssi else ''}).")
    print(f"Kaikki kosketukset: {RAW}, ajoloki: {TXT}")
    if a.tila == "kalibroi" and a.tappi:
        print("G58 Z on tangon pituudella. Vaihda jyrsin ja aja: python3 pidike_probaus.py pitka --tera \"nimi\"")
    elif lens:
        print("Ohjelmat päivitetty. Avaa Candle ja aja linssi_alu_1_ohennus.nc (G58).")
    else:
        print("G58 ja pidike_tila.json päivitetty. Tee ohjelmat tilan perusteella (esim. pinssin generaattori).")


if __name__ == "__main__":
    main()
