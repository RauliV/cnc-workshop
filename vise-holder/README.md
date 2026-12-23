# Latan tarkkuuspidike

Pidike 3 × 20 mm:n alumiinilatalle porakonepenkissä (TTC 450 Pro). Siinä on tuki latan alla, kaksi pehmikettä leukoja vasten ja stoppari X+-päässä. Ensimmäinen käyttö on Lexin alumiinilinssi (`../alu-lens/linssi_alu.py`, G58).


## Ruuvipenkki (mitattu 7.11.2026)
- Porakonepenkki, jossa on sileät valurautaleuat (ei hampaita). Leuat ovat 69,8 mm pitkät X-suunnassa (9.11.; 7.11. arvo 68 oli väärä), ja niiden yläreuna on 21,7 mm pohjasta.
- Leukojen alareunassa on X-suuntainen lovi molemmilla puolilla, koska leuka on istutettu syvennykseen, joka on leukaa matalampi. Lovi on noin 3,1 mm korkea ja noin 3,35 mm syvä leukaa kohti.
- Kiinteän leuan pinnan alareunassa on pyöristetty kouru. Liikkuvan leuan pinnassa on vaakaura pyörötangolle.

## Tiedostot tässä kansiossa
| Tiedosto | Sisältö |
|---|---|
| `pidike.py` | Generaattori. v1: `python3 pidike.py 19.0 2.7 68 20` → `pidike_tuki.stl`, `pidike_pehmike.stl`. v2: `… --ote 2.0 --kulma 2.4 --tuen-pinta 19.4 --tuki` → `*_v2`. v3 (kiila): sama + `--kiila` → `*_v3` |
| `pidike_v4.py` | v4-luonnos: v1:n koukkurakenne, T-profiilin pehmikkeet (kieleke leuan loveen), X+-seinä tuen pysäyttimenä ja kallistuksen kompensointi (`--kallistus gx,gy`, `--pehmike-kallistus`), kansi leuan päälle (`--kansi`), tasku latan päälle (oletus, `--ilman-taskua` pois) → `pidike_tuki_v4.stl`, `pidike_pehmike_v4_Yplus/Yminus.stl`, `pidike_v4.png` |
| v5 | `python3 pidike_v4.py --tasku-paikka tuki` → `pidike_v5_tuki.stl`, `pidike_v5_pehmike_Yplus.stl`, `pidike_v5_pehmike_Yminus.stl` (tasku tuessa: takaseinä + 45°-katto latan pään päällä), kuva `pidike_v5_3d.png` |
| v6 | `python3 pidike_v4.py --v6` → `pidike_v6_tuki.stl` (10.11.): v5:n tuki suorana, ei kallistuksen kompensointia eikä Y+-nastaa (penkki siirretty ja pidike käännetty 180°), takaseinässä koukkuurat auki, joten tuki liukuu pehmikkeiden koukkuihin kummasta päästä tahansa. Pehmikkeet v5. |
| `pidike_vaihtoehdot.py` | Profiilivaihtoehdot A–D3 ja päällekkäisyystarkistus → `pidike_vaihtoehdot.png` |
| `pidike_tuki*.stl`, `pidike_pehmike*.stl` | Mallit. v1 on tulostettu ja tuki tasattu koneella 8.11. v2 ja v3 on suunniteltu, mutta niitä ei ole tulostettu |
| `pidike_leikkaus*.png`, `pidike_sivu*.png`, `pidike_profiili_v3.png` | Esikatselut |
| `alatuki.3mf`, `pehmikkeet.3mf` | Bambu Studio -projektit v1:lle. Tuki on PLA:ta, 40 % täyttö; pehmikkeet ovat PLA-koe |

## Käyttö koneella (tiedostot `../probing/`)
`probe_ui.py` käynnistää nämä omasta kansiostaan, joten ne ovat siellä:
| Tiedosto | Sisältö |
|---|---|
| `pidike_probaus.py` | Latan skannaus pidikkeessä: kalibroi, pitka, pika (pika-Z teränvaihdon jälkeen), tarkistus. Tila `pidike_tila.json`, lokit `pidike_ajo.log` ja `pidike_kosketukset.csv` |
| `pidike_analyysi.py` | Hakuparametrit lokeista → `pidike_parametrit.json` |
| `pidike_tasaus.py` | Tuen yläpinnan tasaus koneen XY-tasoon → `pidike_tasaus*.nc` (ajettu 8.11. Z −3,75 asti) |
| `pidike_stoppari.py` | Stopparin tasaus 1 mm latan pinnan alle → `pidike_stoppari.nc` (ei vielä ajettu) |

## Mitoitus (yhteinen v2/v3)
- Korkeudet ruuvipenkin pohjasta. Ne ovat 0,2 mm:n monikertoja:
  - tuen pinta tulostetaan 19,6 mm:iin ja tasataan 19,4 mm:iin
  - latan pinta 22,4
  - pehmikkeet ja stoppari 21,4, eli 1,0 mm latan pinnan alla
- Ote latan reunasta ja päädystä on 2,0 mm. Esijännitys on 0,1 mm per puoli.
- Stoppari: pinta X 56, eli 22,0 mm linssin keskeltä. Linssin keskikohta on X 34 tuen X−-päästä. Stopparia edeltää ura X 54…56.

## Tila 8.11.2026
Profiilia ei ole vielä valittu. Suositus on D3: kiila painaa tuen pohjaan, alakoukku estää pehmikkeen nousun, ja pehmikkeen pohja jatkuu leuan loveen 45°:n luiskana loven yläreunaa vasten. Puuttuu: loven yläreunan tarkka korkeus kummastakin leuasta, V-profiili leuan uriin ja vastaus kysymykseen "tuet yli kappaleen".

## 40 mm:n latan tuki (8.12.2026)
`python3 pidike_v4.py --v7 --leveys 40 --tasausvara 0.4` → `pidike_v7_tuki_40mm.stl` (Y ±19,9). Tuen pinta on tulosteessa 19,59…20,01, ja se tasataan 19,4:ään. Tasauksessa `pidike_tasaus.py --y 18.4`, jolloin terän reuna on 20,0. Muuten sama kuin 50 mm:n tuki alla. Pinssin latta on 40 mm leveä, eikä 50 mm:n tukea tarvita.

## 50 mm:n latan tuki (8.12.2026)
`python3 pidike_v4.py --v7 --leveys 50 --tasausvara 0.4` → `pidike_v7_tuki_50mm.stl`, vertailukuva `pidike_v7_tuki_50mm.png`.
- Pehmikkeet ovat samat v5-pehmikkeet. Ne siirtyvät leukojen mukana 15 mm ulospäin, ja tuen koukkuurat, siivet ja yläosa on siirretty saman verran. Välit latan reunaan ovat samat kuin 20 mm:n tuessa: yläosa 0,3 mm ja siivet 0,1 mm per puoli.
- `--leveys` on oletuksena 20, ja 20 mm:n tuki on tavu tavulta sama kuin ennen. Muu leveys lisää tiedostonimeen `_<leveys>mm`.
- Tasausvara on 0,4, koska kallistuksen kompensointi (GY 0,0111) on 50 mm:n leveydellä ±0,27 mm. Tuen pinta on tulosteessa 19,53…20,07, ja se tasataan 19,4:ään. Tasauksessa `pidike_tasaus.py --y 23.4`, jolloin terän reuna on 25,0. Probauksessa `--leveys` mitattuna.
- Leveyden pitää olla latan todellinen pienin leveys mikrometrillä mitattuna. Jos latta on kapeampi kuin `--leveys` − 0,2, pehmikkeet osuvat tuen siipiin ennen latan reunaa eivätkä purista lattaa.
