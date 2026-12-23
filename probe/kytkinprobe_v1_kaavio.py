#!/usr/bin/env python3
# Kytkinprobe v1 (10.11.2026): yksinkertainen Z-probe. Alumiinikärki kauluksella pudotetaan tulostettuun
# teränpitimeen, kaulus lepää kartioistukassa (kuristin), kärki pilkistää pitimen aukosta. Alavarsi ruuvataan
# pitimeen, ja sen päässä oleva tact-kytkin ottaa vastaan kärjen nousun. Kierre säätää välin kytkimeen.
# Sivukuva / poikkileikkaus + detalji A (kaulus, istukka, kytkin). Mitat ehdotuksia (mm).
from PIL import Image, ImageDraw, ImageFont
import math

F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
FS = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 12)
FB = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 17)
FBs = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 14)
W, H = 1500, 1060
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)

# ---------------- mitat (mm, z alaspäin, 0 = pitimen yläpää) ----------------
PIN = (-16.0, -4.0)          # 3,175 tappi (holkissa n. 12 mm)
AV_TOP, AV_FLANGE = -6.0, 0.0  # alavarren runko Ø14 (laippa pitimen yläpäätä vasten = lukitusmutteri)
THR = (0.0, 8.0)              # kierre M14×1,5 (alavarsi ulko, pidin sisä)
SW = (4.9, 8.0)               # tact-kytkin 6×6 (runko), painike alaspäin
BTN = (8.0, 8.55)             # painike (ulkonema 0,55)
GAP = 0.05                    # väli painike–kauluksen yläpinta levossa (säädetään kierteellä)
COL = (8.6, 10.1)             # kaulus Ø6 × 1,5, alapinnassa 45°-viiste
CH = 0.6                      # kauluksen viiste
SEAT = (10.1 - CH, 10.1 + 1.45 - CH)  # pitimen 90°-kartioistukka Ø6,2 → Ø3,1
GUIDE = (SEAT[1], 20.0)       # ohjausreikä Ø3,1 (L/D ≈ 2,7)
HOLD_END = 20.0
TIP_CYL_END = 21.6            # kärjen Ø3-lieriö loppuu
TIP_END = 24.0                # kärjen pää (pilkistää 4 mm), kartio 60°, pyöristys R0,5
R_HOLD = 7.0                  # pitimen ulkosäde ylhäällä
R_HOLD_END = 3.0              # pitimen ulkosäde kärjessä

def view(cx, top, S, z0=0.0):
    return lambda x, z: (cx + x * S, top + (z - z0) * S)

def poly(P, pts, fill, out="black", w=1):
    d.polygon([P(*p) for p in pts], fill=fill, outline=out)
    if w > 1:
        d.line([P(*p) for p in pts + [pts[0]]], fill=out, width=w)
def rect(P, x0, z0, x1, z1, fill, out="black"):
    x0, x1 = sorted((x0, x1)); z0, z1 = sorted((z0, z1))
    d.rectangle([P(x0, z0), P(x1, z1)], fill=fill, outline=out)
def label(P, x, z, tx, ty, text, col="black", font=F):
    d.line([P(x, z), (tx - 6, ty + 8)], fill="#999", width=1)
    d.text((tx, ty), text, fill=col, font=font)

C_PLA, C_PLA2, C_AL, C_ST, C_SW, C_BTN = "#f3dcb8", "#e2c79c", "#c9ced6", "#9aa0a8", "#cfe3f5", "#2f6fa8"

def tip_outline():
    """Kärki: kaulus (viisteellä), Ø3-lieriö, 60° kartio, pää R0,5 (likiarvo monikulmiona)."""
    r, rc = 1.5, 3.0
    pts = [(-rc, COL[0]), (rc, COL[0]), (rc, COL[1] - CH), (rc - CH, COL[1]), (r, COL[1]),
           (r, TIP_CYL_END)]
    # kartio puolikulma 30°, pää R0,5: tangenttipiste
    rr, ha = 0.5, math.radians(30)
    zc = TIP_END - rr
    xt, zt = rr * math.cos(ha), zc + rr * math.sin(ha) * 0  # likimain
    pts += [(rr * math.cos(ha), zc + rr * math.sin(ha))]
    for k in range(1, 12):
        a = math.radians(30 + k * 120 / 12)
        pts.append((rr * math.cos(a), zc + rr * math.sin(a)))
    pts += [(-rr * math.cos(ha), zc + rr * math.sin(ha)), (-r, TIP_CYL_END), (-r, COL[1]),
            (-(rc - CH), COL[1]), (-rc, COL[1] - CH)]
    return pts

def holder_halves():
    """Pitimen poikkileikkaus: kaksi puolikasta (vasen, oikea)."""
    out = []
    for s in (-1, 1):
        inner = [(6.0 * s, THR[0]), (6.0 * s, THR[1]), (3.1 * s, COL[0] - 0.5),  # kierteen sisähalkaisija ~ Ø12
                 ]
        pts = [(s * 6.0, THR[0]), (s * R_HOLD, THR[0]), (s * R_HOLD, 12.0), (s * R_HOLD_END, HOLD_END),
               (s * 1.55, HOLD_END), (s * 1.55, SEAT[1]), (s * 3.1, SEAT[0]), (s * 3.1, THR[1]),
               (s * 6.0, THR[1])]
        out.append(pts)
    return out

def draw_assembly(P, detail=False):
    # tappi
    rect(P, -1.5875, PIN[0], 1.5875, PIN[1] + 1.0, C_ST)
    # alavarsi: runko Ø14 ja kierreosa Ø12 (kytkintasku)
    for s in (-1, 1):
        poly(P, [(s * 1.5875, AV_TOP), (s * R_HOLD, AV_TOP), (s * R_HOLD, AV_FLANGE), (s * 6.0, AV_FLANGE),
                 (s * 6.0, THR[1]), (s * 3.3, THR[1]), (s * 3.3, SW[0]), (s * 0.0 + s * 1.5875, SW[0]),
                 (s * 1.5875, PIN[1] + 1.0)][:], C_PLA2)
    rect(P, -1.5875, SW[0], 1.5875, PIN[1] + 1.0, C_PLA2)
    rect(P, -1.5875, PIN[1] - 0.0, 1.5875, PIN[1] + 1.0, C_ST)
    # johtokanava
    rect(P, 2.2, SW[0], 2.9, AV_TOP, "#f6f6f6", "#bbb")
    # kierteen hammastus (kuvallinen)
    for z in [THR[0] + 0.75 + 1.5 * k for k in range(5)]:
        for s in (-1, 1):
            d.line([P(s * 6.0, z - 0.4), P(s * 6.5, z), P(s * 6.0, z + 0.4)], fill="#7a6a50")
    # pidin
    for h in holder_halves():
        poly(P, h, C_PLA)
    # kytkin
    rect(P, -3.0, SW[0], 3.0, SW[1], C_SW, "#2f6fa8")
    rect(P, -1.2, BTN[0], 1.2, BTN[1], C_BTN, C_BTN)
    # kärki
    poly(P, tip_outline(), C_AL, "#555")

# ---------------- pääkuva ----------------
d.text((16, 12), "Kytkinprobe v1: alumiinikärki tulostetussa pitimessä, tact-kytkin alavarren päässä (poikkileikkaus, 10.11.2026)",
       fill="black", font=FB)
d.text((16, 36), "Mitat ehdotuksia (mm). Pelkkä Z. Kytkin NO rinnan probe-tuloon: painallus vetää tulon maihin.",
       fill="#444", font=F)
S = 18
P = view(250, 385, S)
draw_assembly(P)
TX = 430
label(P, 0, -12, TX, 70, "3,175 teräksinen tappi karan holkkiin, puristettu alavarteen", "#333")
label(P, 6.5, -3, TX, 130, "alavarsi (tulostettu, Ø14): johtokanava kytkimeltä ylös", "#7a5a20")
label(P, 6.3, 3.0, TX, 190, "kierre M14×1,5: säätää välin painike–kaulus (1/30 kierros = 0,05 mm), lukitus mutterilla", "#7a5a20")
label(P, 3.0, 6.4, TX, 250, "tact-kytkin alavarren päässä, painike alaspäin (6×6 kuvassa; mitattu kevein valitaan)", "#2f6fa8")
label(P, 0.6, 8.4, TX, 310, "väli levossa 0…0,05 mm (tai kevyt esijännitys: kupu pitää kärjen istukassa)", "#2f6fa8")
label(P, 2.6, 9.3, TX, 370, "kaulus Ø6 × 1,5, alapinta 45°-viiste → keskittyy kartioistukkaan", "#555")
label(P, 4.0, 10.6, TX, 430, "kuristin = 90°-kartioistukka: kärjen lepoasento (mittaketjun tärkein pinta)", "#7a5a20")
label(P, 2.5, 16.0, TX, 490, "ohjausreikä Ø3,1, pituus ≈ 8,5 (L/D ≈ 2,7): pitää kärjen pystyssä", "#7a5a20")
label(P, 5.0, 14.5, TX, 550, "teränpidin (tulostettu), suippenee Ø14 → Ø6", "#7a5a20")
label(P, 0.9, 22.5, TX, 610, "alu-kärki: Ø3-lieriö, 60°-kartio, pää R0,5 (ei terävä, ks. huomio)", "#555")
label(P, 0.0, 24.0, TX, 670, "kärki pilkistää 4 mm", "#555")
# mittaviiva kärjen ulkonema
xa = -4.5
d.line([P(xa, HOLD_END), P(xa, TIP_END)], fill="#c33", width=1)
for z in (HOLD_END, TIP_END):
    d.line([P(xa - 0.4, z), P(xa + 0.4, z)], fill="#c33", width=1)
d.text((P(xa, 22.0)[0] - 30, P(xa, 22.0)[1] - 8), "4", fill="#c33", font=F)
# nuoli: kosketus
x0, y0 = P(0, TIP_END + 3.2)
d.line([(x0, y0 + 50), (x0, y0)], fill="#1c7c3a", width=3)
d.polygon([(x0 - 8, y0 + 4), (x0 + 8, y0 + 4), (x0, y0 - 10)], fill="#1c7c3a")
d.text((x0 + 12, y0 + 20), "Z-kosketus nostaa kärkeä → kaulus painaa kytkintä", fill="#1c7c3a", font=F)

# ---------------- detalji A ----------------
DX, DY = 1010, 600
d.text((DX - 20, DY - 255), "A: kaulus, istukka ja kytkin (n. 3:1)", fill="#c25a00", font=FBs)
sub = Image.new("RGB", (440, 300), "white")
main_d, d = d, ImageDraw.Draw(sub)
PA = view(220, 150, 50, z0=9.0)
draw_assembly(PA, True)
d = main_d
im.paste(sub, (DX - 20, DY - 230))
d.rectangle([DX - 20, DY - 230, DX + 420, DY + 70], outline="#c25a00")
PA2 = lambda x, z: (DX - 20 + PA(x, z)[0], DY - 230 + PA(x, z)[1])
label(PA2, 0.8, 8.3, DX + 40, DY + 90, "painike: laukaisu = väli + kytkimen esiliike", "#2f6fa8", FS)
label(PA2, -2.6, 9.8, DX + 40, DY + 110, "viiste 45° istukkaa vasten: keskittää XY:n ja määrää Z:n", "#555", FS)
label(PA2, -3.6, 10.6, DX + 40, DY + 130, "istukka 90°: pidin tulostetaan kärki alaspäin, kartio ilman tukia", "#7a5a20", FS)
# ---------------- huomiot ----------------
notes = [
    "Mittaketju levossa: holkki → tappi → alavarsi → kierre → kytkimen painike | väli | kaulus → kartioistukka → kärki.",
    "Kierre on samalla säätö: kierrä kunnes kytkin laukeaa (probe_ui näyttää), takaisin 1/30 kierros, lukitse. Toistuvuus: istukka + kupu.",
    "Kärjen pää: terävä alu-kärki 2 N:n voimalla painuu alumiiniin noin 0,05 mm ja tylsyy itse. R0,5-pää painuu noin 1 µm.",
    "Ylimatka: kupu pohjaan heti laukaisun jälkeen. F ≤ 100 mm/min pysähtymismatka on muutama µm, joten riittää kokeisiin.",
    "Jousi (valinnainen): kauluksen ja alavarren väliin painikkeen ympärille, jos kupu ei yksin pidä kärkeä istukassa.",
]
for i, t in enumerate(notes):
    d.text((16, H - 130 + i * 22), t, fill="#333", font=F)

im.save("kytkinprobe_v1_kaavio.png")
print("kytkinprobe_v1_kaavio.png")
