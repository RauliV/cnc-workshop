#!/usr/bin/env python3
# Mikrokytkin-/kosketusproben nivelen periaatekuva: kinemaattinen istukka kahden lautasen välissä.
import math
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 15)
FB = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 17)
im = Image.new("RGB", (1500, 860), "white"); d = ImageDraw.Draw(im)
d.text((14, 10), "Proben nivel: liikkuva lautanen lepää kiinteän piirilevyn 3 istukan varassa (kinemaattinen), jousi painaa sen paikalleen. Mitat suuntaa-antavia, mm.", fill="black", font=FB)
S = 14; cx, top = 360, 70
P = lambda x, z: (cx + x * S, top + z * S)
def rect(x0, z0, x1, z1, fill, out="black"): d.rectangle([P(x0, z0), P(x1, z1)], fill=fill, outline=out)
d.text((30, 44), "Poikkileikkaus", fill="black", font=FB)
rect(-0.8, 0, 0.8, 8, "#bbbbbb"); d.text((P(1.2, 2)), "3,175-varsi karan holkkiin", fill="black", font=F)
rect(-11, 8, 11, 34, "#f4f4f4", "#666666"); d.text((P(11.5, 9)), "kotelo (tuloste tai alumiini)", fill="black", font=F)
# jousi kotelon katosta liikkuvaan lautaseen
for k in range(7):
    z = 8.4 + k * 0.5; d.line([P(-2.5, z), P(2.5, z + 0.25)], fill="#2a6", width=2); d.line([P(2.5, z + 0.25), P(-2.5, z + 0.5)], fill="#2a6", width=2)
d.text((P(-10.5, 9.2)), "esijännitysjousi", fill="#2a6", font=F)
rect(-9, 12, 9, 14, "#9fb7d6")
d.text((P(10.5, 12.4)), "liikkuva lautanen (alumiini), 3 kuulaa alapinnassa", fill="black", font=F)
for x in (-7, 7):
    d.ellipse([P(x - 1.0, 13.6), P(x + 1.0, 15.6)], fill="#555555", outline="black")
    for dx in (-0.9, 0.9):
        d.ellipse([P(x + dx - 0.8, 15.4), P(x + dx + 0.8, 17.0)], fill="#888888", outline="black")
d.text((P(10.5, 15.0)), "istukka: 2 tappia tai kuulaa (V) piirilevyllä", fill="black", font=F)
rect(-10.6, 17.0, -2.0, 18.6, "#c98b3b"); rect(2.0, 17.0, 10.6, 18.6, "#c98b3b")
d.text((P(10.9, 17.2)), "kiinteä istukkalevy = piirilevy (kupari), reikä varrelle", fill="black", font=F)
d.polygon([P(-1.5, 14.0), P(1.5, 14.0), P(0.6, 44), P(-0.6, 44)], fill="#555555")
rect(-11, 22, -8.5, 24, "#dddddd"); rect(8.5, 22, 11, 24, "#dddddd")
d.text((P(11.5, 22.3)), "reiän reuna / rengas = ylimatkan vaste", fill="black", font=F)
d.text((P(1.8, 30)), "CF-PA-varsi, kapenee", fill="black", font=F)
d.ellipse([P(-1.2, 43.4), P(1.2, 45.8)], fill="#b0b8c0", outline="black")
d.text((P(1.6, 44.2)), "kärki: alumiinikuula 3 mm (myös sähköinen kosketin)", fill="black", font=F)
d.text((30, 760), "Sivukosketus kallistaa lautasta kahden istukan varassa -> kolmas aukeaa (tai kaksi, suunnasta riippuen).", fill="black", font=F)
d.text((30, 782), "Z-kosketus nostaa koko lautasen -> kaikki kolme aukeavat. Jousi palauttaa lautasen joka kerta samaan asentoon.", fill="black", font=F)
# ylhäältä
ox, oy, R = 1130, 330, 150
d.text((ox - 200, 44), "Ylhäältä: 3 istukkaa 120° välein", fill="black", font=FB)
d.ellipse([ox - R - 30, oy - R - 30, ox + R + 30, oy + R + 30], outline="#666666", width=2)
for k, ang in enumerate((90, 210, 330)):
    a = math.radians(ang); x, y = ox + R * math.cos(a), oy - R * math.sin(a)
    t = (-math.sin(a), -math.cos(a))
    for s in (-1, 1):
        rx, ry = math.cos(a), -math.sin(a)          # säteen suunta: tapit säteen suuntaisia (V-ura säteittäin)
        d.line([x + s * 10 * t[0] - 22 * rx, y + s * 10 * t[1] - 22 * ry,
                x + s * 10 * t[0] + 22 * rx, y + s * 10 * t[1] + 22 * ry], fill="#888888", width=7)
    d.ellipse([x - 13, y - 13, x + 13, y + 13], fill="#555555")
    d.text((x + 22, y - 8), f"K{k + 1}", fill="black", font=FB)
d.ellipse([ox - 8, oy - 8, ox + 8, oy + 8], fill="#555555")
for i, t in enumerate(["Istukat sarjaan probe-tuloon (NC): mikä tahansa avautuu -> G38 pysähtyy.",
                       "Ohjain lukee K1-K3 erikseen: mikä aukesi -> suunta (6 sektoria), kaikki -> Z.",
                       "Mikrokytkimet (lisänä) lautasten väliin istukoiden väliin pienellä raolla:",
                       "ne eivät kanna lepovoimaa, vain tunnistavat noston. Lepoasento tulee istukoista.",
                       "Laukaisuvoima sivulta ≈ jousivoima × r / L (r istukan säde, L varren pituus),",
                       "Z:ssä ≈ jousivoima. Suuntariippuvuus (3-lohkoisuus) kalibroidaan suunnittain.",
                       "4 istukkaa olisi ylimäärätty: lautanen keinuisi kahden lävistäjän varassa.",
                       "Tappiparit säteen suuntaisia: kuula pääsee liikkumaan säteittäin (lämpölaajeneminen), asento pysyy."]):
    d.text((ox - 330, 560 + i * 24), t, fill="black", font=F)
im.save("nivel_kaavio.png")
