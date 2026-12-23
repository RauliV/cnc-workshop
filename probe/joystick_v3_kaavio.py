#!/usr/bin/env python3
# Joystick-probe v3 (9.11.2026): kuulakärkikynän mekanismi + kaksiosainen mäntä.
# Kiinteä kuulakärki, mäntä messinkisylinterissä, männän osien välissä esijännitetty jousi (ylimatkasuoja),
# yläosan kaulus kovaa vastetta ("katto") vasten, tact-kytkin kiinteästi varren yläpäässä.
# Anturipäässä pelkät anturit, elektroniikka erillisessä ohjausyksikössä.
# Sivukuva / poikkileikkaus + detaljit A (mäntä ja kytkin) ja B (kärki). Mitat arvioita (mm).
from PIL import Image, ImageDraw, ImageFont
import math

F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
FS = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 12)
FB = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 17)
FBs = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 14)
W, H = 1560, 1180
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)

def view(cx, top, S, z0=0.0):
    return lambda x, z: (cx + x * S, top + (z - z0) * S)

def rect(P, x0, z0, x1, z1, fill, out="black", w=1):
    x0, x1 = sorted((x0, x1)); z0, z1 = sorted((z0, z1))
    d.rectangle([P(x0, z0), P(x1, z1)], fill=fill, outline=out, width=w)
def line(P, pts, col="black", w=1):
    d.line([P(*p) for p in pts], fill=col, width=w)
def dashed(P, x0, z0, x1, z1, col, w=1, seg=1.2):
    L = math.hypot(x1 - x0, z1 - z0); n = max(2, int(L / seg))
    for i in range(0, n, 2):
        a, b = i / n, min(1, (i + 1) / n)
        line(P, [(x0 + (x1 - x0) * a, z0 + (z1 - z0) * a), (x0 + (x1 - x0) * b, z0 + (z1 - z0) * b)], col, w)

# ---------------- mitat (mm, z alaspäin) ----------------
PZ = 39.5                     # tikun kiertopiste
SW = (57.6, 59.6)             # tact-kytkimen runko
BT = (59.6, 60.4)             # painike
RING = (60.4, 61.4)           # kiinteä vaste / "katto"
COL = (61.6, 62.4)            # yläosan kaulus (rako 0,2 kattoon)
UP_END = 76.0                 # yläosan (putki) alapää, puristettu olake 75.4–76
SPR = (64.2, 73.6)            # jousi yläosan sisällä
HEAD = (73.6, 75.4)           # alaosan tapin pää (lepää olaketta vasten)
LOW_TOP = 81.0                # alaosan runko alkaa (ylimatkavara 76 → 81)
BALL_C, BALL_R = 105.3, 1.5   # kuula
LOW_BOT = BALL_C - BALL_R     # alaosa painaa kuulan lakea
CYL = (61.4, 100.0)           # messinkisylinteri
VARSI = (63.0, 97.0)
TIP = (97.0, 106.2)           # kiinteä kärkirunko

def internals(P, detail=False):
    """Varren yläpään ja kärjen sisäosat annetulla projektiolla."""
    # messinkisylinteri
    rect(P, -1.75, CYL[0], 1.75, CYL[1], "#e0b84a", "#8a6d00")
    rect(P, -1.25, CYL[0], 1.25, CYL[1], "white", "#8a6d00")
    # kiinteä katto / vaste (rengas, reikä ±1.0)
    rect(P, -3.2, RING[0], -1.0, RING[1], "#7f8c8d"); rect(P, 1.0, RING[0], 3.2, RING[1], "#7f8c8d")
    # tact-kytkin ylösalaisin, painike alas
    rect(P, -2.0, SW[0], 2.0, SW[1], "#d4e6f1", "#2471a3", 2)
    rect(P, -0.8, BT[0], 0.8, BT[1], "#2471a3")
    # yläosa: kaula katon reiästä, kaulus, putkirunko
    rect(P, -0.8, BT[1], 0.8, COL[0], "#c9a227", "#6b5200")
    rect(P, -1.2, COL[0], 1.2, COL[1], "#b8860b", "#6b5200")
    rect(P, -1.2, COL[1], 1.2, UP_END, "#d9b44a", "#6b5200")
    rect(P, -0.7, 64.0, 0.7, 75.4, "white", "#6b5200")      # putken sisäreikä
    # jousi
    n = 9; z0, z1 = SPR; h = (z1 - z0) / n
    for k in range(n):
        line(P, [(-0.6, z0 + k * h), (0.6, z0 + (k + 0.5) * h)], "#1e8449", 2)
        line(P, [(0.6, z0 + (k + 0.5) * h), (-0.6, z0 + (k + 1) * h)], "#1e8449", 2)
    # alaosan tappi: pää, kaula, runko
    rect(P, -0.65, HEAD[0], 0.65, HEAD[1], "#a0a4a8", "#444444")
    rect(P, -0.35, HEAD[1], 0.35, LOW_TOP, "#a0a4a8", "#444444")
    rect(P, -1.2, LOW_TOP, 1.2, LOW_BOT, "#c8a24a", "#6b5200")
    # kiinteä kärkirunko (messinki / uushopea), kartio
    pts = [(-4, TIP[0]), (4, TIP[0]), (4, 101), (2.2, TIP[1]), (-2.2, TIP[1]), (-4, 101)]
    d.polygon([P(*p) for p in pts], fill="#d6c27a", outline="#6b5200")
    rect(P, -1.52, 100.0, 1.52, TIP[1] - 0.25, "white", "#6b5200")
    # huuli (kartio) – aukko ±1.2
    for s in (-1, 1):
        d.polygon([P(s * 1.52, 105.6), P(s * 1.52, TIP[1]), P(s * 1.2, TIP[1])], fill="#d6c27a", outline="#6b5200")
    rect(P, -1.2, LOW_TOP + 18, 1.2, LOW_BOT, "#c8a24a", "#6b5200")   # alaosa kärkirungon sisällä
    # kuula
    d.ellipse([P(-BALL_R, BALL_C - BALL_R), P(BALL_R, BALL_C + BALL_R)], fill="#c9ccd1", outline="#333333", width=2)
    # kärkijohto yläosan kaulasta
    w = 2 if detail else 2
    line(P, [(0.8, 61.0), (2.6, 60.9)], "#c0392b", w)

# ================= päänäkymä =================
S = 8; cx, top = 280, 70
P = view(cx, top, S)
d.text((16, 12), "Joystick-probe v3: kuulakärkikynän mekanismi + kaksiosainen mäntä (sivukuva / poikkileikkaus, 9.11.2026)", fill="black", font=FB)
d.text((16, 36), "Mitat suuntaa-antavia. Z: kuula → mäntä → tact-kytkin. Ylimatka männän sisäisellä jousella. Anturipäässä pelkät anturit.", fill="#444444", font=F)
LX = 24
def lab(z, t, xt=None, col="black", f=F):
    if xt is not None:
        line(P, [(xt, z), (LX - 0.5, z)], "#999999")
    d.text(P(LX, z - 0.9), t, fill=col, font=f)

# holkki, tappi, napa
for s in (-1, 1):
    dashed(P, s * 5.5, 0, s * 5.5, 10, "#888888")
dashed(P, -5.5, 10, 5.5, 10, "#888888")
rect(P, -1.6, 0, 1.6, 14, "#b5b5b5"); lab(4, "karan holkki (ER11?) – tappi 3,175 teräs", 5.5, "#555555")
rect(P, -5, 12, 5, 16, "#cfcfcf"); lab(13.5, "alumiininapa: tappi puristettu keskelle, kuori ruuveilla", 5)
# kuori
rect(P, -18, 16, 18, 52, "#f5f5f5", "#555555", 2); rect(P, -16, 18, 16, 50, "white", "#bbbbbb")
rect(P, -5, 50, 5, 52, "white", "white")
line(P, [(-18, 52), (-5, 52)], "#555555", 2); line(P, [(5, 52), (18, 52)], "#555555", 2)
line(P, [(-5, 50), (-5, 52)], "#555555", 2); line(P, [(5, 50), (5, 52)], "#555555", 2)
lab(17, "kuori (PETG / CF-PA), X-merkki suunnalle", 18)
lab(51.2, "pohjan aukko = sivuliikkeen vaste", 5)
# liitinlevy
rect(P, -15, 19, 15, 21, "#eeeeee"); rect(P, 15, 19.3, 18.6, 20.7, "#555555")
lab(20, "liitinlevy → kaapeli ohjausyksikköön (6 johdinta)", 18.6)
# joystick
rect(P, -13, 29, 13, 30.6, "#2f7d46")
for x in (-11.5, 11.5):
    rect(P, x - 0.4, 22, x + 0.4, 29, "#777777")
rect(P, -8, 30.6, 8, 43, "#3b3b3b")
for s in (-1, 1):
    rect(P, s * 8, 32.5, s * 11, 39.5, "#6a5acd")
d.ellipse([P(-1.1, PZ - 1.1), P(1.1, PZ + 1.1)], fill="#ffcc00", outline="black")
lab(29.8, "joystick-moduuli tikku alaspäin (potentiometrit 3,3 V:sta)", 13)
lab(PZ, "tikun kiertopiste, keskipalautus moduulin jousella", 1.1, "#9a7a00")
# tikku + vastakappale
rect(P, -2.2, 43, 2.2, 51, "#9a9a9a")
rect(P, -4.5, 47, 4.5, VARSI[0], "#e8c38a")
rect(P, -2.25, 47, 2.25, 51.6, "#9a9a9a")
lab(45, "tikun varsi (hattu pois)", 2.2)
lab(53.5, "vastakappale: välyksetön tikkuun; sisällä kytkin ja vaste (detalji A)", 4.5, "#8a5a1a")
# varsi
rect(P, -4, VARSI[0], 4, VARSI[1], "#3a3a3a")
internals(P)
# johtolenkki
pts = [(4.5 + 6 * math.sin(t / 40 * math.pi) + 2 * t / 40, 58 - 23 * t / 40) for t in range(41)]
line(P, pts, "#c0392b", 2); line(P, [pts[-1], (12, 21)], "#c0392b", 2)
line(P, [(2.6, 60.9), (4.5, 58)], "#c0392b", 2); line(P, [(2.0, 58.2), (4.5, 57.6)], "#2471a3", 2)
d.text(P(11.2, 46.0), "löysä", fill="#c0392b", font=FS); d.text(P(11.2, 47.6), "lenkki", fill="#c0392b", font=FS)
lab(25, "johtolenkki: ei saa jäykistää eikä kallistaa tikkua", 12.5, "#c0392b")
lab(68, "ontto CF-PA-varsi, sisällä messinkisylinteri Ø3,5/Ø2,5", 4)
lab(74, "kaksiosainen mäntä Ø2,4 messinki (detalji A)", 1.2, "#6b5200")
lab(101.5, "kiinteä kärkirunko messinki/uushopea (detalji B)", 4)
lab(105.3, "kuula Ø3 (laakerikuula)", BALL_R)
# rajaus detaljeille
d.rectangle([P(-4.8, 56.8), P(4.8, 82)], outline="#d35400", width=2); d.text(P(-7.6, 56.4), "A", fill="#d35400", font=FBs)
d.rectangle([P(-4.8, 99), P(4.8, 107.6)], outline="#d35400", width=2); d.text(P(-7.6, 99), "B", fill="#d35400", font=FBs)
# L ja θ
line(P, [(-23, PZ), (-21, PZ)]); line(P, [(-23, BALL_C + BALL_R), (-21, BALL_C + BALL_R)])
line(P, [(-22, PZ), (-22, BALL_C + BALL_R)], "#555555")
d.text(P(-31, 72), "L ≈ 67 mm", fill="black", font=F); d.text(P(-31, 74), "(kiertopiste–kärki)", fill="#555555", font=FS)
th = math.radians(4); Lk = BALL_C + BALL_R - PZ
dashed(P, 0, PZ, Lk * math.sin(th), PZ + Lk * math.cos(th), "#aa66cc", 2)
d.text(P(-31, 86), "θ: kärjen liike ≈ L·θ", fill="#aa66cc", font=F); d.text(P(-31, 88), "(1° → 1,2 mm)", fill="#aa66cc", font=FS)
line(P, [(-6.5, 113), (-6.5, 108)], "#1e8449", 3); d.polygon([P(-6.5, 107), P(-7.4, 109), P(-5.6, 109)], fill="#1e8449")
d.text(P(-15, 113.4), "Z-kosketus", fill="#1e8449", font=F)

# ================= detalji A =================
S2 = 21; ax, atop = 1010, 70
PA = view(ax, atop, S2, 56.8)
d.text((ax - 110, atop - 26), "A: kytkin, vaste ja kaksiosainen mäntä (n. 2,6:1)", fill="#d35400", font=FBs)
def inset(Pfull, x0, z0, x1, z1, S_, body):
    """Piirtää body(Plocal) erilliseen kuvaan ja liittää rajatun alueen pääkuvaan."""
    global d
    (px0, pz0), (px1, pz1) = Pfull(x0, z0), Pfull(x1, z1)
    sub = Image.new("RGB", (int(px1 - px0) + 1, int(pz1 - pz0) + 1), "white")
    dm = d; d = ImageDraw.Draw(sub)
    body(lambda x, z: (Pfull(x, z)[0] - px0, Pfull(x, z)[1] - pz0))
    d = dm; im.paste(sub, (int(px0), int(pz0)))
    d.rectangle([Pfull(x0, z0), Pfull(x1, z1)], outline="#d35400", width=1)
def bodyA(Q):
    rect(Q, -4.5, 56.8, 4.5, VARSI[0], "#f3dfbf", "#c9a46a")
    rect(Q, -4.0, VARSI[0], 4.0, 82, "#5a5a5a", "#3a3a3a")
    internals(Q, detail=True)
inset(PA, -4.8, 56.8, 4.8, 82, S2, bodyA)
AL = 5.2
def labA(z, t, xt, col="black"):
    line(PA, [(xt, z), (AL - 0.2, z)], "#999999"); d.text(PA(AL, z - 0.45), t, fill=col, font=FS)
labA(58.4, "tact-kytkin 3×4 (NO), kiinteä – johdot eivät liiku", 2.0, "#2471a3")
labA(60.0, "painike: kevyt esijännitys männän kaulaan", 0.8, "#2471a3")
labA(60.9, "kiinteä vaste / ”katto” (rengas)", 3.2, "#555555")
labA(62.0, "kaulus: rako kattoon ≈ kontaktin sulkeutumisliike + 0,03", 1.2, "#6b5200")
labA(63.3, "→ kaulus kattoa vasten ennen kuvun pohjaa", 1.2, "#6b5200")
labA(67.5, "yläosa: messinkiputki, liukuu sylinterissä", 1.2, "#6b5200")
labA(69.5, "jousi esijännitetty 3–4 N > kytkimen voima + kitka", 0.6, "#1e8449")
labA(71.0, "→ mäntä jäykkä, kunnes kytkin laukeaa", 0.6, "#1e8449")
labA(74.5, "lepovaste: tapin pää puristettua olaketta vasten (mittaketjussa)", 0.65, "#444444")
labA(78.5, "ylimatkavara n. 5 mm (jousi antaa periksi)", 0.35, "#444444")
labA(81.3, "alaosa Ø2,4 messinki → kuulalle", 1.2, "#6b5200")
d.text(PA(AL, 64.6), "kärkijohto yläosan kaulasta (liike ≈ 0,2 mm)", fill="#c0392b", font=FS)
line(PA, [(2.6, 60.9), (AL - 0.2, 64.9)], "#c0392b")

# ================= detalji B =================
S3 = 26; bx, btop = 1010, 680
PB = view(bx, btop, S3, 98.6)
d.text((bx - 110, btop - 26), "B: kiinteä kuulakärki (n. 3,3:1)", fill="#d35400", font=FBs)
def bodyB(Q):
    rect(Q, -4.0, 98.6, 4.0, VARSI[1], "#5a5a5a", "#3a3a3a")
    internals(Q, detail=True)
inset(PB, -4.6, 98.6, 4.6, 107.4, S3, bodyB)
BL = 5.0
def labB(z, t, xt, col="black"):
    line(PB, [(xt, z), (BL - 0.2, z)], "#999999"); d.text(PB(BL, z - 0.35), t, fill=col, font=FS)
labB(99.2, "messinkisylinteri päättyy kärkirunkoon", 1.75, "#8a6d00")
labB(101.0, "kärkirunko kiinteä: messinki / uushopea (ei alumiinia: oksidi)", 4.0, "#6b5200")
labB(102.6, "alaosan pää painaa kuulan lakea (paino + kuvun esijännitys)", 1.2, "#6b5200")
labB(104.2, "reikä = kuula + 0,01…0,02 (kalvain)", 1.52)
labB(105.3, "kuula Ø3 pyörii (skannaus)", BALL_R)
labB(106.1, "huuli 90° kartio: keskittää levossa", 1.4, "#6b5200")
d.text(PB(-4.6, 108.0), "Sähköpolku: kuula → alaosa → tapin pää/olake (3–4 N) → yläosa → johto", fill="#c0392b", font=FS)

# ================= alareuna =================
notes = [
    "Linja 1 (ohjausyksikössä, ilman ohjelmaa): kärjen kosketus metalliin TAI Z-kytkin (NO, rinnan) TAI X/Y-ikkunakomparaattori → probe-tulo maihin.",
    "Linja 2: ohjausyksikön ESP32 lukee X/Y, Z ja kärjen tilat jatkuvasti, kalibroi esiliikkeen suunnittain, näyttö ja tallennus palvelimelle.",
    "Voimien järjestys: laukaisu = kytkimen voima < jousen esijännitys (mäntä jäykkä) ja < joystickin napin voima (tikku ei painu ennen laukaisua).",
]
for i, t in enumerate(notes):
    d.text((16, H - 72 + i * 20), t, fill="#333333", font=F)
im.save("joystick_v3_kaavio.png")
print("joystick_v3_kaavio.png")
