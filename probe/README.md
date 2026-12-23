# Kosketusprobe

Kinemaattinen kosketusprobe TTC 450 Pro:lle. Linja 1: istukat ja mikrokytkimet kytketään diodi-TAIn ja NPN:n kautta suoraan GRBL:n probe-tuloon. Linja 2: ESP32-C3 aikaleimaa jokaisen anturin tapahtumat probe_ui:lle.


| Tiedosto | Sisältö |
|---|---|
| `nivel_kaavio.py` → `nivel_kaavio.png` | Nivel: liikkuva lautanen 3 istukan varassa, jousi, ylimatkan vaste |
| `kytkenta_kaavio.py` → `kytkenta_kaavio.png` | Kaksi linjaa: diodi-TAI + NPN probe-tuloon, ohjain ja probe_ui |
| `piirilevy_kaavio.py` → `piirilevy_kaavio.png` | Istukkalevyn sijoittelu (Ø 34, istukat 120°, M1–M3, 8-nap. liitin) |
| `joystick_kotelo_kaavio.py` → `joystick_kotelo_kaavio.png` | Joystick-probe: moduuli kinemaattisella Z-istukalla, ikkunakomparaattorit X/Y |
| `joystick_v3_kaavio.py` → `joystick_v3_kaavio.png` | Joystick-probe v3 (9.11.): kiinteä kuulakärki (kynämekanismi), kaksiosainen mäntä messinkisylinterissä (esijännitetty jousi = ylimatkasuoja), kaulus kattovastetta vasten, kiinteä tact-kytkin; detaljit A ja B |
| `joystick_v2_kaavio.py` → `joystick_v2_kaavio.png` | Joystick-probe v2 (9.11.): naarasvastakappale tikkuun, ontto CF-PA-varsi, alumiinikärki liukuohjauksessa + jousi + mikrokytkin (Z kärjessä) |
| `kytkinprobe_v1_kaavio.py` → `kytkinprobe_v1_kaavio.png` | Kytkinprobe v1 (10.11.): pelkkä Z. Alu-kärki kauluksella tulostetussa teränpitimessä (90°-kartioistukka, ohjausreikä Ø3,1), alavarsi M14×1,5 kierteellä, tact-kytkin alavarren päässä. Myöhemmin alavarsi joystickiin ja turvajousto sinne |
| `kytkinvarsi_v1.py` → `kytkinvarsi_v1_teras.stl`, `kytkinvarsi_v1_tulostettu.stl`, `.png` | Toimintakoe 11.11.: Ø3,175-varsi (teräspuikko reikään tai tulostettu) ja Ø10-pää, jossa tasku 3×4×2-kytkimelle painike alaspäin (0,3 ulkona), juotostila päädyissä ja johtotunnelit kyljen läpi. Ajetaan `~/.venv/cad/bin/python`:lla (manifold3d) |
| `kytkinvarsi_v2.py` → `kytkinvarsi_v2_teras.stl`, `kytkinvarsi_v2_tulostettu.stl`, `.png` | 11.11.: kuten v1, mutta tasku välyksellä 0,2 (4,4 × 3,4 × 1,7) ja kytkimen napojen sivuilla urat 0,6 × 1,4 kontaktilevyille. Suora levy työnnetään kyljestä sisään napaa vasten, johdot juotetaan levyn ulkopäähän. `--kontakti X|Y` valitsee sivut |
| `kytkinvarsi_v3.py` → `kytkinvarsi_v3_teras.stl`, `kytkinvarsi_v3_tulostettu.stl`, `.png` | 11.11.: v2:n tasku, kontaktilevyjen tilalla kuorittu johdin (0,7) juottamatta: reikä Ø0,9 kytkimen päädyn vieressä napojen tasolla (Z 1,2), läpi −Y-kyljestä. +Y-kyljessä yhteinen holkki kuorille (Ø2,7 reiät, Ø2,5 kuori), pohja alustaan asti (ei tukia). Johtimet puristavat kytkimen X:ssä väliinsä |
| `kytkinvarsi_v4.py` → `kytkinvarsi_v4_teras.stl`, `kytkinvarsi_v4_tulostettu.stl`, `.png` | 11.11.: johdin (0,7) kulkee kytkimen jalkojen yli ja painaa ne kiinni (puristus 0,05), pitää samalla kytkimen taskussa. Jalkatila 0,5 päädyissä, tinausikkunat 1,6 kyljen läpi jalan kohdalle. 0,2-suuttimelle (johdin Ø1,0, kuori Ø2,7). Oletus: jalat X-päädyissä rungon pohjan tasolla, ulkonema 0,5 (`--jalka`, `--jalka-h`, `--johdin-x`) |
| `kytkinkarki_sovitus.py` → `kytkinkarki_sovitus.png` | 11.11.: alu-kärki (v1-luonnoksen mitat) v4-varren alla, leikkaus STL:stä. Kaulus Ø6 osuu painikkeeseen keskeltä ja pään alapintaan vasteena noin 0,35:n liikkeen jälkeen |
| `kytkinvarsi_v5.py` → `kytkinvarsi_v5_teras.stl`, `kytkinvarsi_v5_tulostettu.stl`, `.png` | 12.11.: v4 ilman johdonkuoren holkkeja (johtimena rautalanka), johdinreikä Ø1,0 suoraan läpi. Teräksiselle tapille Ø3,175-reikä 7,3 syvä (pohja Z 2,7, 0,35 johtimien yläpuolella). Kolo leveämpi siivekkeille: jalkatila 0,8 / pää koko syvyydeltä, aukko 6,0 × 3,4 (kytkin siivekkeineen sisään alhaalta), johtimet X ±2,40 |
| `kytkinvarsi_v6.py` → `kytkinvarsi_v6_teras.stl`, `.png` | v5 + tapin reikä Ø3,35 (v5:n 3,175 ahdas) + pää Ø18 ja ontto helma 8 mm kytkimen alle, helman sisällä M14×1,5-sisäkierre (+0,2 tulostusvara). Teränpidin ruuvataan helmaan ulkokierteellä, kierre säätää välin. Tulostus yläpinta alustalla. |
| `karkipidin_v6.py` → `karkipidin_v6.stl`, `.png` | Kärjen pidin v6-varteen: ulkokierre M14×1,5 (13,8) × 12 (helma 8 + lukitusmutteri), kuusio 12 × 3, 90°-kartioistukka kauluksen viisteelle (kaulus 0,5 pitimen yläpinnan yläpuolella), ohjausreikä Ø3,1 × 6 alapäässä, muuten Ø3,6. Pituus 15, kärki ulos 4 → kärjen kokonaispituus 19,5. Tulostus kuusio alustalla. |

- `fusion/alukarki_v6/`: Fusion 360 -skripti alumiinikärjestä v6 (pyörähdys, mitat skriptin alussa) + STEP-vienti NX:ää varten (13.11.2026).
- `karkipidin_v7.py` → `karkipidin_v7.stl/png` (13.11.2026): kierre M14×1,5 × 9 (v6: 12) + kartio Ø6,5:een, avainpinnat 10, kuusio pois. Korjattu v6:n virhe: ohjausreikä Ø3,1 × 6 syntyy nyt (v6:ssa koko reikä Ø3,6).
- `kytkinvarsi_v7.py` → `kytkinvarsi_v7_teras.stl/png` (13.11.2026): johdinurat alhaalta auki +Y-kylkeen + helman lovet, juotettu kytkin työnnetään alhaalta. Tinausikkunat pois, helma 6 (v6: 8).
- `fusion/probe_kokoonpano_v6/` ja `fusion/probe_kokoonpano_v7/`: Fusion 360 -skriptit, jotka rakentavat pään kokoonpanon (varsi, pidin, kärki, tappi, kytkin) ja vievät STEP:t. Kierteet kosmeettisina nimellismitoissa.
- `kytkinkarki.py` (13.11.2026): alu-kärjen viimeistely pyöröakselilla pallopäällä. Kerrosrouhinta (ap 0,15, vain siellä missä ainetta on) + viimeistely profiilin offset-käyrällä, vakiopintanopeus (A:n kierrokset säteen mukaan), katkaisu-ura. Profiili `fusion/alukarki_v6`:sta. Ennen ajoa: mittaa halkaisija ja anna `--aihio-d D --kalibroi Zveto D`.
- `demo/`: Probe-Elli-demo (three.js, kokoamisvaiheet), https://claude.ai/artifact/KZwfWp6mhyUyVHyVLUBU94. `probe_elli.html` = pohja + kevennetyt v7-STL:t (36 segmenttiä, kierre 16/nousu) Int16-base64:nä.
- `lahetin_puskuri.py` (14.11.2026): pitkien ohjelmien lähetin merkkilaskennalla (GRBL 128 t puskuri), virhe -> hold + reset, keskeytys -> hold + kara seis, `--alku N` jatkaa. Ei käytä Documentsia (iCloud jumitti 13.11.).
- `veto_hatavara.py`: yksittäinen A-akselin rouhintaveto ilman tiedostoja (`Z kierr/min [pituus]`).
