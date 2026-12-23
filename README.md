# CNC-työpaja / CNC workshop

Omia jyrsin- ja mittausprojekteja harrastekoneella (Two Trees TTC 450 Pro, GRBL 1.1h, A-akseli, diodilaser).
G-koodi, mallit ja esikatselut tuotetaan pääosin omilla Python- ja Swift-generaattoreilla.

*Hobby CNC and metrology projects on a Two Trees TTC 450 Pro (GRBL 1.1h, rotary axis, diode laser). G-code, models and previews are mostly generated with my own Python and Swift scripts. Code comments and notes are in Finnish.*

| Kansio | Sisältö |
|---|---|
| [`probe/`](probe/) | Oma kosketusprobe: kytkinprobe (tact-kytkin, alumiinikärki viimeistelty pyöröakselilla), kinemaattinen ja joystick-luonnokset, kytkentäkaaviot, Fusion 360 -skriptit. Toistuvuus asettumisen jälkeen ±0,7 µm (10 kosketusta; koko sarjan n = 20 hajonta 5 µm). |
| [`probing/`](probing/) | Selaimessa toimiva probaus-UI ja sarjaporttitausta GRBL:lle, askelhaku G38.3:lla, pintaverkko ja koordinaatiston asetus, kiristys- ja tasotestit. |
| [`alu-lens/`](alu-lens/) | Koiran lasien alumiinilinssi 3 × 20 mm latasta: ohennus bilineaarisella pintakompensaatiolla, ääriviiva, V-kaiverrus, TPU-kehys ja lukot (Swift → STL). |
| [`vise-holder/`](vise-holder/) | Latan tarkkuuspidike porakonepenkkiin, versiot v1–v6 ja profiilivertailu. |
| [`relief/`](relief/) | Reliefi lehtikuusilevylle: korkeuskartta ja CAM-generaattori. |
| [`tools/`](tools/) | Yhteiset työkalut: kaiverrus, rasterointi, G-koodin esikatselu, STL-katselin, nollapisteiden tallennus. |

## Koneen huomioita
- Välys noin 0,85 mm. Tarkat liikkeet ajetaan yhteen suuntaan sisäänajolla.
- Sarjayhteys pudottaa välillä merkkejä, joten pitkät ohjelmat lähetetään omalla puskuroivalla lähettimellä (`probe/lahetin_puskuri.py`).
- Toimivat arvot alumiinille 6063: Ø3,175 mm, S9000, F300, lastuamissyvyys 0,15 mm.

## Riippuvuudet
Python 3 (numpy, pillow, pyserial, manifold3d STL-malleihin), Swift (macOS) osaan CAM- ja STL-generaattoreista.

## Lisenssi
[MIT](LICENSE)
