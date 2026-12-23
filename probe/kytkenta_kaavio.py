#!/usr/bin/env python3
# Kosketusproben kytkentä: linja 1 (laitteisto, suoraan GRBL:n probe-tuloon) ja linja 2 (ohjain, tapahtumaloki).
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
FB = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 16)
im = Image.new("RGB", (1600, 900), "white"); d = ImageDraw.Draw(im)
def bx(x, y, w, h, t, fill="#f2f2f2", out="black", f=F):
    d.rectangle([x, y, x + w, y + h], fill=fill, outline=out, width=2)
    for i, line in enumerate(t.split("\n")):
        d.text((x + 8, y + 6 + i * 18), line, fill="black", font=f)
def ar(x0, y0, x1, y1, col="black", w=2):
    d.line([x0, y0, x1, y1], fill=col, width=w)
    import math
    a = math.atan2(y1 - y0, x1 - x0)
    d.polygon([(x1, y1), (x1 - 10 * math.cos(a - 0.4), y1 - 10 * math.sin(a - 0.4)), (x1 - 10 * math.cos(a + 0.4), y1 - 10 * math.sin(a + 0.4))], fill=col)
d.text((14, 10), "Kosketusprobe: kaksi linjaa. Linja 1 = laitteisto (mikä tahansa naksahdus -> GRBL:n kosketus, ei ohjelmaa välissä). "
       "Linja 2 = ohjain lukee kaiken erikseen ja kirjaa.", fill="black", font=FB)
# anturit
ys = [80, 150, 220, 300, 370, 450]
names = ["Istukka K1 (kuula + 2 tappia)", "Istukka K2", "Istukka K3", "Mikrokytkin M1 (NC, lisä)", "Mikrokytkin M2…M4 (NC, lisä)", "Kärki (alumiinikuula) -\nkappaleen hauenleuka GND"]
for y, n in zip(ys, names):
    bx(20, y, 250, 50 if "Kärki" in n else 44, n, fill="#e8eef8" if "Istukka" in n else "#eef8e8" if "Mikro" in n else "#f8efe8")
d.text((20, 520), "Jokainen istukka ja kytkin: toinen puoli GND,\ntoinen oma solmu + ylösveto 10 k (3,3 V).\nLevossa kiinni -> solmu 0. Auki tai katkennut\njohto -> solmu 1 (vikasietoinen).", fill="black", font=F)
# solmut
for y in ys[:5]:
    d.line([270, y + 22, 420, y + 22], fill="black", width=2); d.ellipse([416, y + 18, 424, y + 26], fill="black")
# diodi-OR
bx(470, 80, 220, 330, "Diodi-TAI (1N4148,\n1 per anturi, 3-7 kpl)\n\nmikä tahansa solmu 1\n-> kanta ylös\n\n(laitteistoa, ei ohjelmaa)", fill="#fff4d6")
for y in ys[:5]:
    ar(424, y + 22, 470, y + 22)
bx(740, 200, 200, 90, "NPN (BC547) + 4,7 k\navoin kollektori\n-> vetää probe-tulon\nmaihin", fill="#fff4d6")
ar(690, 245, 740, 245)
bx(1000, 160, 250, 150, "GRBL probe-tulo (A5)\n5 V ylösveto koneen\nohjainkortilla\n0 = kosketus\n(G38.2 / G38.3 kuten nyt)", fill="#ffe0e0", f=FB)
ar(940, 245, 1000, 245, col="#c00000", w=3)
d.text((945, 210), "linja 1", fill="#c00000", font=FB)
# kärki suoraan
d.line([270, ys[5] + 25, 960, ys[5] + 25], fill="#c00000", width=3); ar(960, ys[5] + 25, 1000, 290, col="#c00000", w=3)
d.text((560, ys[5] + 2), "kärki suoraan probe-tuloon (TAI-kytkentä avoimen kollektorin kanssa)", fill="#c00000", font=F)
# ohjain
bx(470, 600, 470, 230, "Ohjain: ESP32-C3 (USB-C) proben kotelossa\n\n- lukee K1-K3, M1-M4 ja kärjen erikseen (keskeytys, aikaleima µs)\n"
   "- lukee myös probe-tulon (jakaja 5 V -> 3,3 V) = koneen näkemä hetki\n- LED: vihreä = valmis, punainen = kosketus, keltainen = vika\n"
   "- summeri kosketuksesta (valinnainen)\n- USB-sarja PC:lle: tapahtumat, tila, kalibrointi\n- (laajennus: 3D-Hall-anturi + magneetti = jatkuva taipuma)", fill="#e8f4ff")
for y in ys[:5]:
    d.line([420, y + 22, 440, y + 22], fill="#2060c0", width=2)
d.line([440, ys[0] + 22, 440, 600], fill="#2060c0", width=2)
d.text((300, 590), "linja 2", fill="#2060c0", font=FB)
d.line([1000, 300, 975, 300, 975, 650, 940, 650], fill="#2060c0", width=2); d.text((800, 576), "probe-tulon tila (jakaja)", fill="#2060c0", font=F)
d.line([270, ys[5] + 40, 300, ys[5] + 40, 300, 700, 470, 700], fill="#2060c0", width=2)
bx(1000, 600, 560, 230, "probe_ui (Mac)\n\n- GRBL-sarja: PRB-rivit kuten nyt\n- proben sarja: tapahtumat 'E t_us maski'\n- yhdistää kosketukseen: mikä laukesi ensin, järjestys,\n  aikaero x syöttö = matka\n"
   "- loki proben_tapahtumat.csv, analyysit (toistettavuus,\n  esiliike suunnittain, kuluminen)\n- kalibrointi: kärjen sähköinen kosketus vs istukat", fill="#e8f4ff")
ar(940, 760, 1000, 760, col="#2060c0", w=2); d.text((950, 735), "USB", fill="#2060c0", font=F)
d.text((1270, 170), "Kaapeli kotelosta:\n- USB-C (virta + data) Macille\n- 2-johtiminen probe-tuloon\n  (signaali + GND)", fill="black", font=F)
im.save("kytkenta_kaavio.png")
