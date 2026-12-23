#!/usr/bin/env python3
# Pidikkeen profiilivaihtoehdot (Y-Z, oikea puoli peilataan). Korkeudet kuten v2/v3: tuen pinta 19,4 (+0,2 tasausvara),
# pehmikkeen yläpinta 21,4, latta 20 x 3 (pinta 22,4). Tarkistaa osien päällekkäisyyden ja piirtää vertailun.
#   python3 pidike_vaihtoehdot.py  -> pidike_vaihtoehdot.png
import math
from PIL import Image, ImageDraw, ImageFont, ImageChops

ZS, FA, T = 19.4, 0.2, 3.0
yi, yr, yo, TOP, LEAD, CH = 9.9, 9.7, 15.0, 21.4, 0.4, 0.6
HT = ZS + FA
t60 = math.tan(math.radians(60))
# Porakonepenkki (7.11.): sileät valurautaleuat, yläreuna 21,7 pohjasta. Leuan alareunassa X-suuntainen lovi
# (leuka on istutettu syvennykseen, leuka syvennystä paksumpi): korkeus noin 3,1, syvyys noin 6,7 yhteensä = 3,35 / leuka.
JAW_TOP = 21.7
KH, KD = 3.1, 3.35               # loven korkeus pohjasta ja syvyys leuan pinnasta (mitattu noin)
BC = 0.3                         # väkäsen välys loven kattoon ja pohjaan

def mirror(R):
    """Oikean puolen ääriviiva (alhaalta ylös, päättyy keskiviivan yläpuolelle) -> koko profiili."""
    return R + [(-y, z) for y, z in reversed(R)]

def top(R_lower):
    return R_lower + [(yr, HT - CH), (yr - CH, HT)]

nose = [(yo, TOP), (yi + LEAD, TOP), (yi, TOP - LEAD)]

V = {}

# A: v1 (tulostettu): koukku tuen uraan, uran ulkoseinä roikkuu -> tuki tukimateriaalin päällä, koukku estää joustoa
V["A"] = dict(
    nimi="A  v1 (nykyinen)",
    tuki=mirror([(5.85, 0), (5.85, 4.5), (7.5, 4.5), (7.5, 2.1), (yi, 2.1), (yi, 6.0), (yr, 6.0)] + top([])[0:2]),
    pehmike=[(6.0, 0), (yo, 0)] + nose + [(yi, 1.6), (7.5, 1.6), (7.5, 4.0), (6.0, 4.0)],
    plus=["lukitsee Y:n ja Z:n, liukuu X:ssä paikalleen"],
    miinus=["uran ulkoseinä ilmassa: tuki vain tukimateriaalilla", "koukku kiinni seinässä: pehmike ei jousta 0,1 ulos"],
    tuloste="tuki ylösalaisin tuilla, pehmike pystyyn")

# B: v1 korjattu: koukku tukeen (jalan päässä, sisäpinta 45° yli), ura ja huuli pehmikkeeseen.
#    Tuki pystyyn, pehmike ulkopinta alustaa vasten -> molemmat ilman tukia. Lukitsee Y:n molempiin suuntiin ja Z:n.
V["B"] = dict(
    nimi="B  v1 korjattu: koukku tukeen",
    tuki=mirror([(12.4, 0), (12.4, 4.0), (10.4, 4.0), (11.4, 3.0), (11.4, 1.6), (8.0, 1.6), (8.0, 6.0), (yr, 6.0 + yr - 8.0)]
                + top([])[0:2]),
    pehmike=[(12.6, 0), (yo, 0)] + nose + [(yi, 5.8 + yi - 8.0), (8.15, 5.95), (8.15, 1.9), (11.2, 1.9), (11.2, 2.8),
                                          (10.2, 3.8), (10.2, 4.3), (12.6, 4.3)],
    plus=["lukitsee Y:n molempiin suuntiin ja Z:n kuten v1", "liukuu X:ssä paikalleen, välykset 0,15-0,3",
          "nojaus tuen kylkeen Y 8,0 (kuten v1), nokka jousta"],
    miinus=["monimutkaisin, ohut koukku (1 mm)", "ei paina tukea alas"],
    tuloste="tuki pystyyn, pehmike ulkopinta alas")

# C: v3 kiila: tuen leveä jalka, 60° viiste, pehmike nojaa ylhäältä -> kiristys painaa tukea alas ja keskittää
V["C"] = dict(
    nimi="C  v3 kiila",
    tuki=mirror([(11.9, 0), (11.9, 2.0), (yr, 2.0 + (11.9 - yr) * t60)] + top([])[0:2]),
    pehmike=[(12.1, 0), (yo, 0)] + nose + [(yi, 2.0 + (11.9 - yi) * t60), (12.1, 2.0 - 0.2 * t60)],
    plus=["yksinkertainen, painaa tuen pohjaan 0,58 x voima", "keskittää tuen Y:ssä"],
    miinus=["pehmike voi nousta (sama voima ylös)", "ei lukitse mitään leuat auki"],
    tuloste="tuki pystyyn, pehmike ulkopinta alas")

# D: kiila + alakoukku: tuen jalan reuna on kärki (alapinta 45°, yläpinta 60°), pehmike kiertää sen kuin pyrstö.
#    Kiila painaa tuen alas, pehmikkeen väkänen jalan alla estää pehmikettä nousemasta.
apex_y, apex_z, col_y, col_z = 11.9, 4.5, 8.0, 0.6
D_t = mirror([(col_y, 0), (col_y, col_z), (apex_y, col_z + apex_y - col_y), (yr, apex_z + (apex_y - yr) * t60)] + top([])[0:2])
V["D"] = dict(
    nimi="D  kiila + alakoukku",
    tuki=D_t,
    pehmike=[(col_y + 0.2, 0), (yo, 0)] + nose + [(yi, apex_z + (apex_y - yi) * t60), (11.8, apex_z + (apex_y - 11.8) * t60),
                                                (12.15, apex_z + (apex_y - 11.8) * t60), (12.15, 0.3 + 12.15 - col_y),
                                                (col_y + 0.2, 0.3 + 0.2)],
    plus=["painaa tuen alas ja keskittää (kuten C)", "väkänen jalan alla: pehmike ei nouse", "leveä pohja, tulostuu pohjallaan",
          "työnnetään sivulta paikalleen"],
    miinus=["Y lukittu vain sisäänpäin (leuka pitää)"],
    tuloste="tuki pystyyn, pehmike pohjallaan")

# D2: D + väkäset leuan alareunan loveen: pehmikkeen pohja jatkuu ulospäin loveen (Z 0…2,8, Y 15…18,05).
#     Pehmike ei nouse leuasta eikä putoa leuan auetessa; puristus leuan pinnasta loven yläpuolelta.
bt, bo = KH - BC, yo + KD - BC
V["D2"] = dict(V["D"])
V["D2"].update(nimi="D2  kiila + alakoukku + väkäset leuan loveen",
    pehmike=[(col_y + 0.2, 0), (bo, 0), (bo, bt), (yo, bt)] + V["D"]["pehmike"][2:],
    plus=["kuten D, lisäksi väkänen leuan loveen:", "pehmike ei nouse eikä putoa leuan auetessa",
          "pohja 9,9 leveä, tulostuu pohjallaan"],
    miinus=["loven mitat noin (3,1 x 3,35): tarkista", "pehmike työnnetään leukaan ennen tukea"],
    tuloste="tuki pystyyn, pehmike pohjallaan")

# D3: D + pehmikkeen pohja loveen 45°-luiskana, joka nojaa loven yläreunaan (leuan pinnan alareuna Y 15, Z 3,1).
#     Kiristettäessä loven reuna painaa luiskaa sisään ja alas: pehmike painuu pohjaan, kiila painaa tuen pohjaan.
#     Viivakosketus reunassa: paikka ei riipu loven sisämuodosta. Luiskan kärki 0,3 loven pohjasta ja syvyydestä.
lr = KH - 1.8                    # luiskan alapää Z (luiska 45°, kärki Y yo + 1,8)
V["D3"] = dict(V["D"])
V["D3"].update(nimi="D3  kiila + alakoukku + 45° luiska leuan loveen",
    pehmike=[(col_y + 0.2, 0), (yo + 1.8, 0), (yo + 1.8, lr), (yo, KH)] + V["D"]["pehmike"][2:],
    plus=["kiristys painaa pehmikkeen pohjaan (luiska", "  loven yläreunaa vasten) ja kiila tuen pohjaan",
          "kaikki osat aina samassa asennossa, ei nousua", "pohja 8,6 leveä, tulostuu pohjallaan, ei ulokkeita"],
    miinus=["loven yläreunan korkeus (3,1) mitoittaa luiskan: tarkista", "pehmike asetetaan leukaan ennen tukea"],
    tuloste="tuki pystyyn, pehmike pohjallaan")

# E: yksiosainen U: tuki ja seinämät samaa kappaletta, rako tuen pinnan alta Z 6:een, seinä joustaa juurestaan
E_body = [(-yo, 0), (yo, 0)] + nose + [(yi, ZS), (yr - 0.9 + 0.3, ZS)]
V["E"] = dict(
    nimi="E  yksiosainen U",
    tuki=[(yo, 0), (yo, TOP), (yi + LEAD, TOP), (yi, TOP - LEAD), (yi, 6.0), (8.9, 6.0), (8.9, HT - CH), (8.3, HT),
          (-8.3, HT), (-8.9, HT - CH), (-8.9, 6.0), (-yi, 6.0), (-yi, TOP - LEAD), (-yi - LEAD, TOP), (-yo, TOP), (-yo, 0)],
    pehmike=None,
    plus=["ei liitoksia: aina sama, ei kokoonpanoa", "stoppari samassa kappaleessa"],
    miinus=["latta tuettu vain ±8,9 (ohennus ±9,48)", "liikkuvan leuan nousu kallistaa koko kappaletta",
            "materiaali: kompromissi tuen jäykkyyden ja seinän jouston välillä"],
    tuloste="pystyyn, ei tukia")


def poly_mask(P, S, W, H, cx, base):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon([(cx + y * S, base - z * S) for y, z in P], fill=255)
    return im


def overlap(a, b):
    S, W, H = 40, 40 * 40, 25 * 40
    m = ImageChops.multiply(poly_mask(a, S, W, H, W // 2, H - 10), poly_mask(b, S, W, H, W // 2, H - 10))
    return sum(1 for v in m.getdata() if v > 128) / S / S


def area(P):
    return sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) / 2


V = {k: V[k] for k in ["A", "B", "C", "D", "D2", "D3"]}
for k, v in V.items():
    assert area(v["tuki"]) > 0, k
    if v["pehmike"]:
        assert area(v["pehmike"]) > 0, k
        ov = overlap(v["tuki"], v["pehmike"])
        latta_in = overlap(v["tuki"], [(y + 0.1, z) for y, z in v["pehmike"]])
        v["ov"] = (ov, latta_in)
        print(f"{k}: päällekkäin vapaana {ov:.3f} mm², pehmike 0,1 ulos {latta_in:.3f} mm²")

F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
FB = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 17)
CW, CHH = 620, 560
img = Image.new("RGB", (CW * 3, CHH * 2 + 40), "white")
assert len(V) == 6
d = ImageDraw.Draw(img)
d.text((14, 10), "Pidikkeen profiilivaihtoehdot (poikkileikkaus Y-Z, mm). Keltainen = tuki, sininen = pehmike, harmaa = latta 20 x 3,"
       " punainen = tasaustaso 19,4, harmaa reunoilla = leuat (sileä valurauta, yläreuna 21,7, alareunassa lovi noin 3,1 x 3,35)."
       " Pehmikkeet ja stoppari 21,4 = 1,0 latan alla, ote 2,0.", fill="black", font=F)
for i, (k, v) in enumerate(V.items()):
    ox, oy = (i % 3) * CW, 40 + (i // 3) * CHH
    S = 15
    cx, base = ox + CW // 2, oy + 380
    P = lambda y, z: (cx + y * S, base - z * S)
    d.rectangle([ox + 4, oy + 4, ox + CW - 4, oy + CHH - 4], outline="#cccccc")
    d.text((ox + 14, oy + 10), v["nimi"], fill="black", font=FB)
    d.line([P(-21, 0), P(21, 0)], fill="gray", width=2)
    for sg in (1, -1):   # leuka: hammaslevy + runko, kolo levyn alla
        d.polygon([P(sg * y, z) for y, z in [(yo, KH), (yo, JAW_TOP), (yo + 5, JAW_TOP), (yo + 5, 0.0),
                                              (yo + KD, 0.0), (yo + KD, KH)]], fill="#bbbbbb", outline="#888888")
    d.polygon([P(y, z) for y, z in v["tuki"]], fill="#e8c46a" if v["pehmike"] else "#7fb0e0", outline="black")
    if v["pehmike"]:
        for s in (1, -1):
            d.polygon([P(s * y, z) for y, z in v["pehmike"]], fill="#3a7bd5", outline="black")
    d.line([P(-yr, ZS), P(yr, ZS)], fill="red", width=1)
    d.polygon([P(-10, ZS), P(10, ZS), P(10, ZS + T), P(-10, ZS + T)], fill="#cfd8dc", outline="black")
    ty = base + 14
    d.text((ox + 14, ty), "Tulostus: " + v["tuloste"], fill="black", font=F); ty += 20
    for t in v["plus"]:
        d.text((ox + 14, ty), "+ " + t, fill="#1b6e20", font=F); ty += 18
    for t in v["miinus"]:
        d.text((ox + 14, ty), "- " + t, fill="#b00020", font=F); ty += 18
    if "ov" in v:
        d.text((ox + 14, ty), f"päällekkäisyys: vapaana {v['ov'][0]:.2f} mm², pehmike 0,1 ulos {v['ov'][1]:.2f} mm²",
               fill="gray", font=F)
# selite otsikkoriville (kaikki 6 ruutua käytössä)
ox, oy = 0, -10000
d.rectangle([ox + 4, oy + 4, ox + CW - 4, oy + CHH - 4], outline="#cccccc")
txt = ["Kaikissa:", "- tuen pinta tulostetaan 19,6, tasataan 19,4", "- pehmikkeet ja stoppari 21,4 = 1,0 latan alla",
       "- ote latan reunasta 2,0 mm, esijännitys 0,1 / puoli", "- X: stoppari tuessa, päätykulmat (B: vain toinen pää,",
       "  koska pehmike liukuu X:ssä paikalleen)", "", "Pehmike nojaa kiristettäessä tukeen alaosastaan",
       "ja joustaa yläosastaan latan reunaa vasten.",
       "Leuan kolo / kiinteän leuan lovi lisätään valittuun", "vaihtoehtoon, kun mitat ovat tiedossa."]
for j, t in enumerate(txt):
    d.text((ox + 20, oy + 20 + j * 20), t, fill="black", font=F)
img.save("pidike_vaihtoehdot.png")
print("pidike_vaihtoehdot.png")
