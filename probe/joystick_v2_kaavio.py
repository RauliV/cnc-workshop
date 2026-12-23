#!/usr/bin/env python3
# Joystick-probe v2 (9.11.2026): kuori karaan tapilla, joystick tikku alaspäin, naarasvastakappale tikkuun,
# ontto CF-PA-varsi, alumiinikärki aksiaalisessa liukuohjauksessa + jousi + mikrokytkin (Z).
# Sivukuva / poikkileikkaus. Mitat arvioita (mm), tarkentuvat kun moduulin ja tikun mitat on mitattu.
from PIL import Image, ImageDraw, ImageFont
import math

F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
FS = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 12)
FB = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 17)
W, H = 1080, 1120
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
S = 8; cx, top = 300, 70
P = lambda x, z: (cx + x * S, top + z * S)

def rect(x0, z0, x1, z1, fill, out="black", w=1):
    x0, x1 = sorted((x0, x1)); z0, z1 = sorted((z0, z1))
    d.rectangle([P(x0, z0), P(x1, z1)], fill=fill, outline=out, width=w)
def line(pts, col="black", w=1):
    d.line([P(*p) for p in pts], fill=col, width=w)
def dashed(x0, z0, x1, z1, col, w=1, n=None):
    L = math.hypot(x1 - x0, z1 - z0); n = n or max(2, int(L / 1.2))
    for i in range(0, n, 2):
        a, b = i / n, min(1, (i + 1) / n)
        line([(x0 + (x1 - x0) * a, z0 + (z1 - z0) * a), (x0 + (x1 - x0) * b, z0 + (z1 - z0) * b)], col, w)
LX = 25  # selitteiden x (mm)
def lab(z, t, xt=None, col="black", f=F):
    """Selite oikealle, ohut viiva kohteeseen (xt, z)."""
    if xt is not None:
        line([(xt, z), (LX - 0.5, z)], "#999999")
    d.text(P(LX, z - 0.9), t, fill=col, font=f)

d.text((16, 12), "Joystick-probe v2: sivukuva / poikkileikkaus (nykyinen käsitys 9.11.2026)", fill="black", font=FB)
d.text((16, 36), "Mitat suuntaa-antavia. Z tunnistetaan kärjessä (jousi + mikrokytkin), X/Y joystickin potentiometreistä.", fill="#444444", font=F)

# --- karan holkki ja tappi ---
for s in (-1, 1):
    dashed(s * 5.5, 0, s * 5.5, 10, "#888888")
dashed(-5.5, 10, 5.5, 10, "#888888")
rect(-1.6, 0, 1.6, 14, "#b5b5b5")
lab(4, "karan holkki (ER11?) – tappi 3,175 teräs", 5.5, "#555555")
rect(-5, 12, 5, 16, "#cfcfcf")
lab(13.5, "alumiininapa: tappi puristettu keskelle, kuori ruuveilla", 5)

# --- kuori ---
rect(-18, 16, 18, 52, "#f5f5f5", "#555555", 2)
rect(-16, 18, 16, 50, "white", "#bbbbbb")
rect(-5, 50, 5, 52, "white", "white")           # pohjan aukko
line([(-18, 52), (-5, 52)], "#555555", 2); line([(5, 52), (18, 52)], "#555555", 2)
line([(-5, 50), (-5, 52)], "#555555", 2); line([(5, 50), (5, 52)], "#555555", 2)
lab(17, "kuori (PETG / CF-PA), X-merkki suunnalle", 18)
lab(51.2, "pohjan aukko = sivuliikkeen vaste (rajaa tikun kulman)", 5)

# --- ohjainlevy ---
rect(-15, 19, 15, 21, "#e3f0ff")
lab(20, "ohjainlevy: ESP32-C3 (linja 2) + LM393-komparaattorit (linja 1), LED", 15)

# --- joystick-moduuli (tikku alaspäin) ---
rect(-13, 29, 13, 30.6, "#2f7d46")               # PCB
for x in (-11.5, 11.5):
    rect(x - 0.4, 22, x + 0.4, 29, "#777777")       # tukipylväät
rect(-8, 30.6, 8, 43, "#3b3b3b")                 # kardaanikotelo
for s in (-1, 1):
    rect(s * 8, 32.5, s * 11, 39.5, "#6a5acd")       # potentiometrit
PZ = 39.5                                         # tikun kiertopiste
d.ellipse([P(-1.1, PZ - 1.1), P(1.1, PZ + 1.1)], fill="#ffcc00", outline="black")
lab(29.8, "joystick-moduuli (5 V -komponentti, X/Y-potentiometrit)", 13)
lab(36, "potentiometrit X / Y (syöttö 3,3 V → suoraan ESP32-C3:n ADC:lle)", 11, "#4b3cad")
lab(PZ, "tikun kiertopiste, keskipalautus moduulin omalla jousella", 1.1, "#9a7a00")

# --- tikku ---
rect(-2.2, 43, 2.2, 51, "#9a9a9a")
lab(45, "tikun varsi (hattu pois)", 2.2)

# --- vastakappale ---
rect(-4.5, 47, 4.5, 57, "#e8c38a")
rect(-2.25, 47, 2.25, 51.6, "#9a9a9a")            # tikku istukassa
lab(54, "naarasvastakappale: välyksetön (puristus / liima + lukitus)", 4.5, "#8a5a1a")

# --- johtolenkki kuoreen ---
pts = []
for i in range(41):
    t = i / 40
    pts.append((4.5 + 6 * math.sin(t * math.pi) + 2 * t, 55 - 21 * t))
line(pts, "#c0392b", 2); line([pts[-1], (12, 21)], "#c0392b", 2)
d.text(P(11.2, 46.0), "löysä", fill="#c0392b", font=FS)
d.text(P(11.2, 47.6), "lenkki", fill="#c0392b", font=FS)
lab(25, "johtolenkki: ei saa jäykistää eikä kallistaa tikkua", 12.5, "#c0392b")

# --- ontto CF-PA-varsi ---
VZ0, VZ1 = 57, 97
rect(-4, VZ0, 4, VZ1, "#3a3a3a")
rect(-2.5, VZ0, 2.5, VZ1, "white", "#3a3a3a")
for k, col in enumerate(("#c0392b", "#2471a3", "#1e8449")):
    x = -1.4 + k * 1.4
    line([(x, VZ0), (x, 79)], col, 2)
lab(62, "ontto CF-PA-varsi (Ø8 / Ø5)", 4)
lab(66, "3 johdinta: kärki (punainen), kytkin NC (sininen), GND (vihreä)", 2.5)

# --- mikrokytkin, jousi, holkki, kärki ---
line([(-1.4, 79), (-2.45, 79.5), (-2.45, 87.5), (-1.5, 88.2)], "#c0392b", 2)
rect(-2.4, 79, 2.4, 84, "#d4e6f1", "#2471a3", 2)  # mikrokytkin
rect(-0.5, 84, 0.5, 85.2, "#2471a3")              # painin
lab(81.5, "mikrokytkin (subminiatyyri / detector switch), NC", 2.4, "#2471a3")
rect(-1.5, 85.4, 1.5, 106, "#c9ccd1", "#555555")  # alumiinitappi
rect(-2.3, 89, 2.3, 90, "#999999")                # kaulus
for k in range(5):
    z = 85.6 + k * 0.7
    line([(-2.0, z), (2.0, z + 0.35)], "#1e8449", 2); line([(2.0, z + 0.35), (-2.0, z + 0.7)], "#1e8449", 2)
lab(87, "jousi: esijännitys + kytkimen voima < moduulin napin voima", 2.3, "#1e8449")
lab(89.5, "kaulus = alaraja, lepää holkin päällä", 2.3)
rect(-2.5, 90, 2.5, 101, "#d4a017")               # messinkiholkki (varren sisällä / päässä)
rect(-1.5, 90, 1.5, 106, "#c9ccd1", "#555555")     # tappi holkin läpi (leikkaus)
lab(95, "liukuohjaus: messinkiholkki, pituus ≥ 2–3 × d, + kiertoesto", 2.5, "#8a6d00")
d.ellipse([P(-1.6, 105), P(1.6, 108.2)], fill="#c9ccd1", outline="#555555")
lab(106.6, "alumiinikärki Ø3 = sähköinen kosketus (linja 1) ja kalibrointi", 1.6)
lab(84.6, "yläraja: tapin pää painimen vasteeseen ennen ylimatkan loppua", 0.5, "#555555")

# Z-nuoli
line([(-6.5, 112), (-6.5, 101)], "#1e8449", 3)
d.polygon([P(-6.5, 100), P(-7.4, 102.2), P(-5.6, 102.2)], fill="#1e8449")
d.text(P(-14.5, 112.4), "Z-painallus → jousi → kytkin", fill="#1e8449", font=F)

# --- L ja kulma θ ---
line([(-23, PZ), (-21, PZ)]); line([(-23, 106.6), (-21, 106.6)])
line([(-22, PZ), (-22, 106.6)], "#555555")
d.text(P(-31, 72), "L ≈ 67 mm", fill="black", font=F)
d.text(P(-31, 74), "(kiertopiste–kärki)", fill="#555555", font=FS)
th = math.radians(4)
dashed(0, PZ, (106.6 - PZ) * math.sin(th), PZ + (106.6 - PZ) * math.cos(th), "#aa66cc", 2)
d.text(P(5.5, 99.0), "θ: kärjen liike ≈ L·θ", fill="#aa66cc", font=F)
d.text(P(5.5, 100.9), "(1° → 1,2 mm)", fill="#aa66cc", font=FS)

# --- alareunan muistiinpanot ---
notes = [
    "Linja 1: kärjen kosketus metalliin TAI mikrokytkin TAI X/Y-ikkunakomparaattori → avoin kollektori → GRBL probe.",
    "Linja 2: ESP32-C3 lukee X/Y-jännitteet jatkuvasti ja tikun lepoarvon juuri ennen kosketusta → esiliike kalibroidaan suunnittain.",
    "Tikun pystyvälys: painovoima pitää varren välyksen alareunassa → vakio esiliike Z:ssa, kalibroidaan pois.",
]
for i, t in enumerate(notes):
    d.text((16, H - 70 + i * 20), t, fill="#333333", font=F)
im.save("joystick_v2_kaavio.png")
print("joystick_v2_kaavio.png")
