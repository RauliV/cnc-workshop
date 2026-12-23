#!/usr/bin/env python3
# Joystick-proben kotelo: moduuli kinemaattisella Z-istukalla, tikku alas, jatkovarsi ja alumiinikärki.
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
FB = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 16)
im = Image.new("RGB", (1760, 900), "white"); d = ImageDraw.Draw(im)
S = 11; cx, top = 330, 60
P = lambda x, z: (cx + x * S, top + z * S)
def rect(x0, z0, x1, z1, fill, out="black", w=1): d.rectangle([P(x0, z0), P(x1, z1)], fill=fill, outline=out, width=w)
def lab(x, z, t, col="black"): d.text(P(x, z), t, fill=col, font=F)
d.text((14, 10), "Joystick-probe: kotelo karan holkissa, moduuli kinemaattisella Z-istukalla, tikku alaspäin. Suuntaa-antava poikkileikkaus.", fill="black", font=FB)
rect(-0.8, 0, 0.8, 9, "#bbbbbb"); lab(1.3, 2, "3,175 teräsvarsi (puristettu alumiininapaan)")
rect(-4, 8, 4, 11, "#c8c8c8"); lab(4.5, 8.8, "alumiininapa: varsi keskelle, kotelo ruuveilla")
rect(-20, 11, 20, 46, "#f4f4f4", "#666666", 2); lab(20.6, 11.4, "kotelo (PETG/CF-PA), X-merkki suunnalle")
rect(-17, 13, 17, 17, "#e8f4ff"); lab(-16.4, 13.6, "ohjainlevy: ESP32-C3, komparaattorit, LED")
for k in range(6):
    z = 17.5 + k * 0.6; d.line([P(-3, z), P(3, z + 0.3)], fill="#2a6", width=2); d.line([P(3, z + 0.3), P(-3, z + 0.6)], fill="#2a6", width=2)
lab(3.6, 18.2, "Z-jousi (esijännitys)", "#2a6")
rect(-15, 21.2, 15, 23.2, "#9fb7d6"); lab(20.6, 21.4, "kantolevy (FR4): moduuli alapinnassa")
for x in (-12, 12):
    d.ellipse([P(x - 1, 22.6), P(x + 1, 24.6)], fill="#555555")
    for dx in (-0.9, 0.9): d.ellipse([P(x + dx - 0.8, 24.4), P(x + dx + 0.8, 26.0)], fill="#888888")
rect(-19, 26, -10.5, 27.6, "#c98b3b"); rect(10.5, 26, 19, 27.6, "#c98b3b")
lab(20.6, 24.4, "Z-istukat: 3 kuulaa + tappiparit (2 näkyy)")
lab(20.6, 26.2, "istukkalevy kotelon sisäreunassa")
rect(-13, 23.2, 13, 26.8, "#3a6ea5"); lab(-12.4, 24.2, "joystick-moduuli (piirilevy)", "white")
rect(-6, 26.8, 6, 31, "#222222"); lab(-5.6, 27.6, "kardaani + 2 pot.", "white")
lab(6.6, 29.0, "+ painonappi")
d.polygon([P(-1.6, 31), P(1.6, 31), P(0.7, 70), P(-0.7, 70)], fill="#555555")
lab(2, 40, "tikku + jatkovarsi (CF-PA tai alumiini)")
rect(-8, 44, -6, 46, "#dddddd"); rect(6, 44, 8, 46, "#dddddd"); lab(8.6, 44.2, "pohjan reikä = sivuliikkeen vaste")
d.ellipse([P(-1.4, 69), P(1.4, 71.8)], fill="#b0b8c0", outline="black"); lab(1.8, 69.8, "alumiinikuula 3 mm (myös sähköinen kosketin)")
tx = 1000
lines = [("Toiminta", True),
         ("X/Y: tikun kallistus -> potentiometrit (analoginen). Linja 1: ikkunakomparaattori", False),
         ("  (LM393 x 2) kummallekin akselille -> avoin kollektori suoraan probe-tuloon.", False),
         ("  Linja 2: ohjain lukee jännitteet jatkuvasti = taipuma ja suunta.", False),
         ("Z (painallus) erityishuolella: koko moduuli kantolevyineen lepää", False),
         ("  3 kinemaattisen istukan varassa, jousi painaa alas. Kärjen nosto", False),
         ("  nostaa kantolevyn -> istukat aukeavat = tarkka ja toistuva Z-laukaisu.", False),
         ("  Moduulin oma painonappi jää rinnalle (lisätieto, ei paikoitus).", False),
         ("Kärki: sähköinen kosketus metallilla -> kalibroi kaikki muut.", False),
         ("", False),
         ("Miksi Z näin", True),
         ("Moduulin painonappi: voima noin 2-3 N, liike noin 0,3-0,5 mm, kardaanissa", False),
         ("  pystyvälystä -> Z vaihtelisi kymmenyksiä. Istukat palauttavat lepoasennon", False),
         ("  samaksi joka kerta; jousivoima valitaan (esim. 1-2 N), ei napin mukaan.", False),
         ("Ylimatka: kantolevy nousee jousta vastaan, kotelon kansi rajoittaa.", False),
         ("", False),
         ("Kotelo", True),
         ("Napa alumiinia (varsi keskeltä), kotelo tulosteena. Suunta: tasopinta", False),
         ("  tai merkki X-akselille; kulma kalibroidaan probauksella.", False),
         ("Kaapeli: USB-C + 2-johdin probe-tuloon, vedonpoisto. Kara ei käynnisty", False),
         ("  probe kiinni (lukitus probe_ui:hin).", False)]
y = 60
for t, b in lines:
    d.text((tx, y), t, fill="black", font=FB if b else F); y += 24 if b else 21
im.save("joystick_kotelo_kaavio.png")
