#!/usr/bin/env python3
# Istukkalevyn (pyöreä piirilevy, yksipuolinen kupari, eristysjyrsintä V-terällä) sijoittelu ylhäältä.
import math
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
FB = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 16)
im = Image.new("RGB", (1500, 820), "white"); d = ImageDraw.Draw(im)
S = 16; cx, cy = 360, 420
P = lambda x, y: (cx + x * S, cy - y * S)
d.text((14, 10), "Istukkalevy ylhäältä (Ø 34, FR4 1,6 mm, kupari ylöspäin). Mitat mm, suuntaa-antavia.", fill="black", font=FB)
R0 = 17
d.ellipse([P(-R0, R0), P(R0, -R0)], fill="#d9a066", outline="black", width=2)
d.ellipse([P(-3.5, 3.5), P(3.5, -3.5)], fill="white", outline="black", width=2)
d.text((P(-3, -4.2)), "reikä Ø7 varrelle", fill="black", font=F)
seats = []
for k, ang in enumerate((90, 210, 330)):
    a = math.radians(ang); r = 11.0
    x, y = r * math.cos(a), r * math.sin(a); t = (-math.sin(a), math.cos(a))
    seats.append((x, y))
    for s_ in (-1, 1):   # kaksi erillistä kuparisaareketta, tapit säteen suuntaan
        px, py = x + s_ * 1.6 * t[0], y + s_ * 1.6 * t[1]
        poly = [(px + dx * math.cos(a) + dy * t[0], py + dx * math.sin(a) + dy * t[1]) for dx, dy in [(-3.5, -1.1), (3.5, -1.1), (3.5, 1.1), (-3.5, 1.1)]]
        d.polygon([P(*q) for q in poly], fill="#e8c080", outline="black")
        d.line([P(px - 3 * math.cos(a), py - 3 * math.sin(a)), P(px + 3 * math.cos(a), py + 3 * math.sin(a))], fill="#666666", width=9)
    d.text((P(x + 2.4 * math.cos(a) + 2.5, y + 2.4 * math.sin(a) + 1.5)), f"K{k + 1}", fill="black", font=FB)
for k, ang in enumerate((30, 150, 270)):     # mikrokytkimet istukoiden väliin
    a = math.radians(ang); r = 11.0; x, y = r * math.cos(a), r * math.sin(a)
    d.rectangle([P(x - 2.0, y + 1.5), P(x + 2.0, y - 1.5)], fill="#bfe3b5", outline="black")
    d.text((P(x - 1.8, y - 1.8)), f"M{k + 1}", fill="black", font=F)
for i in range(8):                               # liitin reunalla
    d.rectangle([P(-8.75 + i * 2.5 - 0.8, -13.2), P(-8.75 + i * 2.5 + 0.8, -14.8)], fill="#e8c080", outline="black")
d.text((P(-12, -17.6)), "liitin 8-nap. (2,54): GND, K1, K2, K3, M1, M2, M3, kärki", fill="black", font=F)
tx = 640
lines = ["Istukka = kaksi erillistä kuparisaareketta, kummallakin teräs-",
         "tappi (Ø1,5-2, esim. neulalaakerin rulla tai poranvarsi), juotettu",
         "tai liimattu johtavalla liimalla. Kuula yhdistää tapit = kytkin kiinni.",
         "",
         "Toinen saareke GND (yhteinen kehä), toinen oma solmu -> liitin.",
         "Jäljet eristysjyrsitään V-terällä (V30), ura 0,3-0,4 mm.",
         "",
         "Liikkuva lautanen EI saa yhdistää kuulia toisiinsa: jos lautanen on",
         "alumiinia, kuulat oikosulkisivat istukat. Lautanen siksi FR4:stä",
         "(toinen piirilevy) tai muovista, kuulat liimattuina, tai kuulat",
         "eristysholkeissa. Sama koskee varren kiinnitystä.",
         "",
         "Mikrokytkimet M1-M3 istukoiden väliin, painin ylöspäin, rako",
         "lautaseen 0,05-0,1 säätöprikalla: laukeavat vasta noston alkaessa.",
         "",
         "Ohjainkortti (ESP32-C3 + diodit, NPN, vastukset, LED) erillisenä",
         "levynä kotelon yläosassa jousen vieressä, liitin kaapelilla.",
         "Kärjen johto: ohut lanka varren sisällä tai pinnassa lautaselle,",
         "sieltä taipuisa johdin liittimeen (ei saa jäykistää lautasta)."]
for i, t in enumerate(lines):
    d.text((tx, 60 + i * 22), t, fill="black", font=F)
im.save("piirilevy_kaavio.png")
