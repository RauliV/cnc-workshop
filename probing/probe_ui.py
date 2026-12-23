#!/usr/bin/env python3
# Browser UI for probe_loki.py. Only listens on this Mac.
# Usage: python3 probe_ui.py [--log file.csv] [--http 8765], Windows: py probe_ui.py. Needs probe_loki.py beside it.
# Close Candle first, only one program can hold the serial port.
import argparse, contextlib, csv, io, json, os, queue, select, signal, subprocess, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

from probe_loki import Grbl, Log, beep, list_ports, offsets, parse_status, probe, step_probe

NO_PIN = ("Ohjain ei ole ilmoittanut kontaktia tilarivillä (Pn:P), joten vahti ei näkisi sitä. "
          "Probaus ja askeltava probaus toimivat silti, koska ohjain valvoo niissä kontaktia itse.")
HERE = os.path.dirname(os.path.abspath(__file__))
PIDIKE = os.path.join(HERE, "pidike_probaus.py")
PIDIKE_STATE = os.path.join(HERE, "pidike_tila.json")
LIMITS = {"dist": (0.01, 3), "feed": (0.5, 50), "lift": (0.05, 5), "step": (0.001, 0.1), "dwell": (0, 5)}


class Machine:
    def __init__(self, log_path):
        self.log = Log(log_path)
        self.log_path = log_path
        self.g = None
        self.jobs = queue.Queue()
        self.lock = threading.Lock()
        self.p = SimpleNamespace(dist=0.5, feed=2.0, lift=0.2, step=0.01, dwell=0.3)
        self.watch = False
        self.watch_name = ""
        self.cancel = False
        self.st = dict(connected=False, port="", raw="", state="-", m=None, w=None, wcs="", contact=False,
                       busy=False, reset=False)
        self.msgs = []
        self.off = None
        self.pin_seen = False    # the lamp and watch rely on Pn:P, which some firmwares never report
        self.io = threading.Lock()   # sarjaportin käyttö: kysely ja työt
        self.sub = None              # käynnissä oleva pidike_probaus.py
        self.prompt = ""             # sen odottama kehote
        self.answered = None         # juuri vastattu kehote: se ei saa palata ennen uutta tulostetta

    def say(self, text):
        with self.lock:
            self.msgs = (self.msgs + [f"{time.strftime('%H:%M:%S')}  {text}"])[-200:]

    def connect(self, port):
        if self.g:
            return
        self.g = Grbl(port)
        time.sleep(2)
        while self.g.line(0.2) is not None:
            pass
        self.st.update(connected=True, port=port, reset=self.g.reset_seen)
        self.say(f"Yhdistetty: {port}")
        if self.g.reset_seen:
            self.say("GRBL käynnistyi uudelleen. Konekoordinaatit ovat voineet nollautua, tarkista sijainti.")
        threading.Thread(target=self.loop, daemon=True).start()

    def refresh_offsets(self):
        try:
            self.st["wcs"], self.off = offsets(self.g)
        except (KeyError, ValueError):
            pass

    def poll(self):
        raw = self.g.status()
        m, contact = parse_status(self.g, raw)
        state = raw[1:].split("|")[0]
        w = [a - b for a, b in zip(m, self.off)] if self.off else None
        rising = contact and not self.st["contact"]
        self.pin_seen |= contact
        self.st.update(raw=raw, state=state, m=m, w=w, contact=contact)
        if rising and self.watch:
            beep()
            self.log.add(self.g, self.watch_name, "vahti", m)

    def loop(self):
        self.refresh_offsets()
        while True:
            if self.sub:
                time.sleep(0.2)
                continue
            try:
                job = self.jobs.get(timeout=0.15)
            except queue.Empty:
                try:
                    with self.io:
                        if not self.sub:
                            self.poll()
                except RuntimeError as e:
                    if str(e).startswith("vioittunut"):   # pudonneita merkkejä tilarivillä: seuraava kysely
                        continue
                    if self.st["state"] != "Ei yhteyttä":
                        self.say(f"{e}. Väärä portti, kone sammuksissa tai Candle vielä auki?")
                    self.st["state"] = "Ei yhteyttä"
                except (ValueError, KeyError, AttributeError, OSError) as e:
                    self.say(f"Tilarivin luku epäonnistui ({e}), jatketaan.")
                continue
            self.st["busy"] = True
            out = io.StringIO()
            try:
                with self.io, contextlib.redirect_stdout(out):
                    job()
            except RuntimeError as e:
                out.write(f"Virhe: {e}\n")
            for line in out.getvalue().splitlines():
                if line.strip():
                    self.say(line.strip())
            if self.st["state"] in ("Idle", "-"):
                self.refresh_offsets()
            self.st["busy"] = False

    def repeat(self, n, name):
        z = []
        for _ in range(n):
            if self.cancel:
                self.say("Toistomittaus keskeytetty.")
                break
            w = probe(self.g, self.log, self.p, name)
            if w is None:
                break
            z.append(w[2])
        if len(z) > 1:
            mean = sum(z) / len(z)
            sd = (sum((v - mean) ** 2 for v in z) / (len(z) - 1)) ** 0.5
            print(f"{len(z)} mittausta: Z-vaihteluväli {max(z) - min(z):.4f}, hajonta {sd:.4f}")

    def raw(self, line):
        lines, _ = self.g.cmd(line)
        print(f"{line}  ->  " + " ".join(lines))
        if line.upper() == "$X":          # a failed probe can leave G91 active
            self.g.cmd("G90")

    def latta(self, d):
        """Ajaa pidike_probaus.py:n. Portti suljetaan ajon ajaksi ja avataan sen jälkeen uudelleen."""
        tila = d.get("tila")
        if tila not in ("kalibroi", "pitka", "tarkistus", "pika"):
            raise ValueError("Tuntematon tila")
        if self.sub or self.st["busy"] or not self.jobs.empty():
            raise ValueError("Edellinen työ on vielä kesken")
        args = [sys.executable, "-u", PIDIKE, tila, "--port", self.st["port"]]
        for k in ("leveys", "paksuus", "z", "pudotus", "toistot", "kohdat", "pituusero"):
            v = str(d.get(k, "")).strip().replace(",", ".")
            if v:
                args += [f"--{k}", str(int(float(v))) if k in ("toistot", "kohdat") else str(float(v))]
        xy = [str(d.get(k, "")).strip().replace(",", ".") for k in ("x", "y")]
        if all(xy):
            args += ["--xy"] + [str(float(v)) for v in xy]
        dia = float(str(d.get("d", "3.175")).replace(",", ".") or 3.175)
        if d.get("anturi") == "tappi":
            args += ["--tappi", f"{dia:g}", "--tera", f"tappi {dia:g}"]
        elif d.get("anturi") == "jyrsin":
            args += ["--tera", f"{dia:g} tasapää"]
        if d.get("ei_edellista"):
            args += ["--ei-edellista"]
        if d.get("x_tallennettu"):
            args += ["--x-tallennettu"]
        with self.io:
            self.watch = False
            self.g.close()
            self.g = None
            self.st.update(state="Latta-ajo", busy=True)
            self.say("$ " + " ".join(args[2:]))
            self.sub = subprocess.Popen(args, cwd=HERE, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, bufsize=0)
        threading.Thread(target=self.latta_read, daemon=True).start()

    def latta_read(self):
        """Tulosteet viesteihin rivi kerrallaan. Rivi, joka jää ilman rivinvaihtoa, on kehote."""
        fd, buf = self.sub.stdout.fileno(), b""
        while True:
            r = select.select([fd], [], [], 0.3)[0]
            chunk = os.read(fd, 4096) if r else None
            if chunk == b"":
                break
            if chunk:
                buf += chunk
                if b"\n" in chunk:
                    self.answered = None            # rivi päättyi: seuraava avoin rivi on uusi kehote
                *lines, buf = buf.split(b"\n")
                for ln in lines:
                    if ln.strip():
                        self.say(ln.decode(errors="replace").rstrip())
            text = buf.decode(errors="replace").strip()
            if text and not r and text != self.answered:
                self.prompt = text
        if buf.strip():
            self.say(buf.decode(errors="replace").strip())
        code = self.sub.wait()
        self.prompt = ""
        self.say(f"Latta-ajo päättyi ({'ok' if code == 0 else 'virhe ' + str(code)}). Yhdistetään uudelleen.")
        port = self.st["port"]
        for _ in range(10):
            try:
                self.g = Grbl(port)
                break
            except SystemExit as e:
                self.say(str(e)); time.sleep(1)
        time.sleep(2)
        while self.g and self.g.line(0.2) is not None:
            pass
        if self.g and self.g.reset_seen:
            self.st["reset"] = True
            self.say("GRBL käynnistyi uudelleen. Konekoordinaatit ovat voineet nollautua, tarkista sijainti.")
        self.st.update(busy=False, connected=bool(self.g))
        self.sub = None
        if self.g:
            self.refresh_offsets()

    def latta_answer(self, text):
        if not self.sub:
            raise ValueError("Latta-ajo ei ole käynnissä")
        if not self.prompt:
            raise ValueError("Latta-ajo ei odota vastausta")
        self.say(f"> {text or 'Enter'}")
        self.answered, self.prompt = self.prompt, ""
        self.sub.stdin.write((text + "\n").encode()); self.sub.stdin.flush()

    def api(self, d):
        op = d.get("op")
        if op == "connect":
            self.connect(d["port"])
            return
        if op == "latta_in":
            return self.latta_answer(str(d.get("text", "")))
        if op == "latta_stop" or (op == "hold" and self.sub):
            if self.sub:
                self.sub.send_signal(signal.SIGINT)      # pidike_probaus lähettää syötönpidon ja lopettaa
                self.say("Latta-ajo: keskeytys (syötönpito). Kone jää Hold-tilaan: Jatka ajaa keskeytetyn lyhyen liikkeen loppuun.")
            return
        if self.sub:
            raise ValueError("Latta-ajo on käynnissä: käytä sen Keskeytä-nappia")
        if op == "analyysi":
            r = subprocess.run([sys.executable, os.path.join(HERE, "pidike_analyysi.py")], cwd=HERE,
                               capture_output=True, text=True, timeout=60)
            for ln in (r.stdout + r.stderr).splitlines():
                if ln.strip():
                    self.say(ln.rstrip())
            return
        if op in ("tasaus", "stoppari"):
            args = [sys.executable, os.path.join(HERE, "pidike_tasaus.py" if op == "tasaus" else "pidike_stoppari.py")]
            for k, f in (("paksuus", "--paksuus"),) + ((("max", "--max"),) if op == "tasaus" else ()):
                v = str(d.get(k, "")).strip().replace(",", ".")
                if v:
                    args += [f, str(float(v))]
            r = subprocess.run(args, cwd=HERE, capture_output=True, text=True, timeout=60)
            for ln in (r.stdout + r.stderr).splitlines():
                if ln.strip():
                    self.say(ln.rstrip())
            return
        if op == "latta":
            if not self.g:
                raise ValueError("Ei yhteyttä koneeseen")
            return self.latta(d)
        if not self.g:
            raise ValueError("Ei yhteyttä koneeseen")
        # realtime commands go straight to the port, also in the middle of a job
        if op == "hold":
            self.cancel = True
            self.g.write(b"!")
            self.say("Syötönpito.")
        elif op == "resume":
            self.cancel = False
            self.g.write(b"~")
            self.say("Jatketaan.")
        elif op == "params":
            for k, (lo, hi) in LIMITS.items():
                if k in d:
                    v = float(d[k])
                    if not lo <= v <= hi:
                        raise ValueError(f"{k}: sallittu alue {lo}–{hi}")
                    setattr(self.p, k, v)
        elif op == "watch":
            if d["on"] and not self.pin_seen:
                raise ValueError(NO_PIN)
            self.watch, self.watch_name = bool(d["on"]), d.get("name", "")
            self.say("Kontaktivahti päällä." if self.watch else "Kontaktivahti pois.")
        else:
            if self.st["busy"] or not self.jobs.empty():
                raise ValueError("Edellinen työ on vielä kesken")
            self.cancel = False
            name = d.get("name", "")
            if op == "probe":
                self.jobs.put(lambda: probe(self.g, self.log, self.p, name))
            elif op == "step":
                self.jobs.put(lambda: step_probe(self.g, self.log, self.p, name))
            elif op == "repeat":
                n = int(d["n"])
                if not 2 <= n <= 50:
                    raise ValueError("Toistoja 2–50")
                self.jobs.put(lambda: self.repeat(n, name))
            elif op == "jog":
                axis, dist = d["axis"], float(d["dist"])
                if axis not in "XYZ" or abs(dist) > 10:
                    raise ValueError("Virheellinen siirto")
                if axis == "Z" and dist < 0 and self.st["contact"]:
                    raise ValueError("Anturi on kontaktissa, Z-alas estetty")
                feed = 100 if axis == "Z" else 500
                self.jobs.put(lambda: self.g.cmd(f"$J=G91 {axis}{dist} F{feed}"))
            elif op == "raw":
                line = d["line"].strip()
                if line:
                    self.jobs.put(lambda: self.raw(line))
            else:
                raise ValueError("Tuntematon komento")

    def snapshot(self):
        rows = []
        if os.path.exists(self.log_path):
            with open(self.log_path, newline="", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))[-300:]
        with self.lock:
            msgs = list(self.msgs)
        pid, par = {}, {}
        with contextlib.suppress(OSError, ValueError):
            pid = json.load(open(PIDIKE_STATE))
        with contextlib.suppress(OSError, ValueError):
            par = json.load(open(os.path.join(HERE, "pidike_parametrit.json")))
        return dict(self.st, latta_ajo=bool(self.sub), prompt=self.prompt, pidike=pid, param=par, p=vars(self.p), watch=self.watch, pin_seen=self.pin_seen, msgs=msgs, rows=rows, log=self.log_path,
                    ports=list_ports())


def handler(machine, host):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, body, kind="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host") != host:
                return self.send(403, b"{}")
            if self.path == "/state":
                self.send(200, json.dumps(machine.snapshot()).encode())
            elif self.path == "/":
                self.send(200, PAGE.encode(), "text/html; charset=utf-8")
            else:
                self.send(404, b"{}")

        def do_POST(self):
            # The custom header blocks requests from other websites: they could otherwise move the machine.
            if self.headers.get("Host") != host or self.headers.get("X-Probe-UI") != "1":
                return self.send(403, b"{}")
            try:
                n = int(self.headers.get("Content-Length", 0))
                machine.api(json.loads(self.rfile.read(n)))
                self.send(200, b'{"ok":true}')
            except (ValueError, KeyError, OSError) as e:
                self.send(400, json.dumps({"error": str(e)}).encode())
    return H


PAGE = r"""<!doctype html><html lang="fi"><head><meta charset="utf-8"><title>Probe-loki</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
:root{--bg:#f4f4f1;--card:#fff;--text:#1d1f21;--muted:#666b70;--line:#d9d9d4;--accent:#28567a;--ok:#1d7f4a;--bad:#b3261e;--warn:#fbeed0;--warntext:#6b4a00}
@media(prefers-color-scheme:dark){:root{--bg:#17191b;--card:#212427;--text:#e8e8e5;--muted:#a0a5a9;--line:#383c40;--accent:#7fb2d9;--ok:#4cc184;--bad:#f0746b;--warn:#403410;--warntext:#f3d98f}}
*{box-sizing:border-box}body{margin:0;padding:16px;background:var(--bg);color:var(--text);font:15px/1.4 -apple-system,system-ui,sans-serif}
main{max-width:1180px;margin:auto;display:grid;gap:12px;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)}
@media(max-width:820px){main{grid-template-columns:minmax(0,1fr)}}
section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;min-width:0}
h2{font-size:13px;margin:0 0 10px;color:var(--muted);font-weight:600}
.top{grid-column:1/-1;display:flex;gap:10px;align-items:center;flex-wrap:wrap}.top b{font-size:16px;margin-right:auto}
button,select,input{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:7px;padding:7px 10px}
input,select{min-width:0}button{cursor:pointer}button:hover:not(:disabled){border-color:var(--accent)}button:disabled{opacity:.45;cursor:default}
button.main{background:var(--accent);border-color:var(--accent);color:var(--card);font-weight:600}
button.stop{background:var(--bad);border-color:var(--bad);color:#fff;font-weight:700;padding:9px 18px}
.coords{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.coords div{background:var(--bg);border-radius:7px;padding:8px}
.coords small{color:var(--muted);display:block}.coords span{font:600 24px/1.2 ui-monospace,Menlo,monospace}.coords em{font:12px ui-monospace,Menlo,monospace;color:var(--muted);font-style:normal}
.lamp{display:flex;align-items:center;gap:10px;margin:10px 0 0;padding:9px 12px;border-radius:7px;background:var(--bg);font-weight:600}
.lamp i{width:16px;height:16px;border-radius:50%;background:var(--line)}.lamp.on{color:var(--ok)}.lamp.on i{background:var(--ok)}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:10px}.row label{display:flex;gap:6px;align-items:center;color:var(--muted);font-size:13px}.row input[type=number]{width:78px}
.jog{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;margin-top:10px}.jog span{align-self:center;text-align:center;color:var(--muted);font-size:13px}
#banner{grid-column:1/-1;background:var(--warn);color:var(--warntext);padding:10px 14px;border-radius:8px;display:none}
table{width:100%;border-collapse:collapse;font:13px ui-monospace,Menlo,monospace}th{color:var(--muted);text-align:right;font-weight:500}th:first-child,td:first-child{text-align:left;overflow-wrap:anywhere}td{text-align:right;padding:3px 0;border-top:1px solid var(--line)}th{padding:3px 0}
.scroll{max-height:290px;overflow:auto}#msgs{font:12px/1.5 ui-monospace,Menlo,monospace;white-space:pre-wrap;overflow-wrap:anywhere;max-height:190px;overflow:auto;color:var(--muted)}
#stats{margin:8px 0;font-size:13px}#err{color:var(--bad);font-size:13px;min-height:18px;margin-top:8px}
</style></head><body><main>
<div class="top section"><b>Probe-loki</b><select id="port"></select><button id="conn">Yhdistä</button><span id="state"></span>
<button id="resume">Jatka</button><button class="stop" id="hold">SEIS</button></div>
<div id="banner"></div>
<section><h2 id="wcs">Työkoordinaatit</h2><div class="coords" id="co"></div><div class="lamp" id="lamp"><i></i><span>Ei kontaktia</span></div><div id="rawst" style="font:12px ui-monospace,Menlo,monospace;color:var(--muted);margin-top:6px;overflow-wrap:anywhere"></div>
<div class="row"><label>Pisteen nimi <input id="name" placeholder="esim. L vasen" style="width:150px"></label></div>
<div class="row"><button class="main act" id="p">Probaa</button><button class="act" id="a">Askeltava probaus</button><button class="act" id="r">Toista</button><input id="n" type="number" min="2" max="50" value="10" style="width:64px" aria-label="Toistojen määrä"><label><input type="checkbox" id="w"> Piippaa ja kirjaa kontakti</label></div>
<div class="row"><label>Matka <input data-p="dist" type="number" step="0.1"> mm</label><label>Syöttö F <input data-p="feed" type="number" step="0.5"></label><label>Nosto <input data-p="lift" type="number" step="0.05"> mm</label><label>Askel <input data-p="step" type="number" step="0.001"> mm</label><label>Odotus <input data-p="dwell" type="number" step="0.1"> s</label></div>
<div id="err"></div></section>
<section><h2>Siirrot</h2><div class="row"><label>Siirto <select id="js"><option>0.01<option>0.05<option selected>0.1<option>0.5<option>1<option>5<option>10</select> mm</label></div><div id="jog"></div>
<div class="row"><input id="raw" placeholder="G-koodi, esim. G0 X10 tai $#" style="flex:1"><button class="act" id="send">Lähetä</button><button class="act" id="unlock">$X</button></div><h2 style="margin-top:14px">Viestit</h2><div id="msgs"></div></section>
<section style="grid-column:1/-1"><h2>Latta pidikkeessä (pidike_probaus.py)</h2><div id="pid" style="font:13px ui-monospace,Menlo,monospace;color:var(--muted);overflow-wrap:anywhere"></div>
<div class="row"><b style="font-size:13px">Pikakomennot:</b><span id="presets"></span></div><div id="preset_info" style="font-size:13px;color:var(--muted);margin-top:4px"></div>
<div class="row"><label>Tila <select id="lt"><option value="kalibroi">skannaus (kalibroi): paikka, kulma, mitat ja pinta</option><option value="tarkistus">tarkistus: latta vaihdettu tai tuki tasattu, sama terä</option><option value="pika">pika-Z: terä vaihdettu, latta paikallaan (keskikohta + 2 tarkistusta)</option><option value="pitka">pitkä: terä vaihdettu, koko pintaverkko</option></select></label></div>
<div class="row"><label>Anturi <select id="lt_anturi"><option value="tappi">tappi (varsi alaspäin)</option><option value="jyrsin">jyrsin 3.175 tasapää</option></select></label><label>Ø <input id="lt_d" value="3.175" style="width:64px"></label><label>Leveys <input id="lt_leveys" placeholder="mikrometri" style="width:90px"></label><label>Paksuus <input id="lt_paksuus" placeholder="mikrometri" style="width:90px"></label><label>Odotettu Z <input id="lt_z" placeholder="auto" style="width:90px"></label><label>Pituusero enint. <input id="lt_pituusero" placeholder="auto" style="width:56px"> mm</label><label>Arvio X <input id="lt_x" placeholder="kone" style="width:90px"></label><label>Y <input id="lt_y" placeholder="kone" style="width:90px"></label><label>Toistot <input id="lt_toistot" type="number" min="2" max="15" placeholder="auto" style="width:64px"></label><label>Y-kohtia <input id="lt_kohdat" type="number" min="2" max="20" value="5" style="width:64px"></label><label>Reunahaun pudotus <input id="lt_pudotus" value="0.5" placeholder="0.15" style="width:64px"> mm</label><label><input type="checkbox" id="lt_prev" checked> Edellinen ajo lähtöarvoiksi (nopeampi haku)</label><label><input type="checkbox" id="lt_xsaved"> Stopparipää edellisestä tappiajosta (ei probata stopparin yli)</label></div>
<div class="row"><button class="main" id="lrun">Probaa latta</button><button id="lreset">Palauta tallennetut</button><button class="stop" id="lstop">Keskeytä latta-ajo</button><button id="lan">Analysoi ajot</button><button id="ltas">Tee tuen tasausohjelma</button><button id="lsto">Tee stopparin tasausohjelma</button><label>Enint. <input id="lt_max" value="1.0" style="width:56px"> mm</label></div>
<div id="lprompt" style="display:none;margin-top:10px;padding:10px 12px;border-radius:8px;background:var(--warn);color:var(--warntext)"><div id="lpt" style="font-weight:600"></div>
<div class="row"><button class="main" id="lok">Enter</button><button id="lk">k</button><button id="le">e</button><input id="lans" placeholder="muu vastaus" style="width:160px"><button id="lsend">Lähetä</button></div></div></section>
<section style="grid-column:1/-1"><h2 id="logname">Mittaukset</h2><div id="stats"></div><div class="scroll"><table><thead><tr><th>Aika ja nimi</th><th>Tapa</th><th>X</th><th>Y</th><th>Z</th><th>Kone Z</th></tr></thead><tbody id="rows"></tbody></table></div></section>
</main><script>
const $=i=>document.getElementById(i);let S=null,lastMsgs=0,lastRows=-1;
async function api(o){$('err').textContent='';const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Probe-UI':'1'},body:JSON.stringify(o)});if(!r.ok){const e=await r.json();$('err').textContent=e.error||'Virhe'}}
const name=()=>$('name').value.trim();
$('conn').onclick=()=>api({op:'connect',port:$('port').value});$('hold').onclick=()=>api({op:'hold'});$('resume').onclick=()=>api({op:'resume'});
$('p').onclick=()=>api({op:'probe',name:name()});$('a').onclick=()=>api({op:'step',name:name()});$('r').onclick=()=>api({op:'repeat',n:+$('n').value,name:name()});
$('w').onchange=e=>api({op:'watch',on:e.target.checked,name:name()});
$('send').onclick=()=>{api({op:'raw',line:$('raw').value});$('raw').value=''};$('raw').onkeydown=e=>{if(e.key==='Enter')$('send').click()};$('unlock').onclick=()=>api({op:'raw',line:'$X'});
document.querySelectorAll('[data-p]').forEach(i=>i.onchange=()=>api({op:'params',[i.dataset.p]:+i.value}));
$('jog').innerHTML=['X','Y','Z'].map(a=>`<div class="jog"><button class="act" data-j="${a}" data-s="-1">${a} −</button><span>${a}</span><button class="act" data-j="${a}" data-s="1">${a} +</button></div>`).join('');
document.querySelectorAll('[data-j]').forEach(b=>b.onclick=()=>api({op:'jog',axis:b.dataset.j,dist:+b.dataset.s*+$('js').value}));
const lv=k=>$('lt_'+k).value.trim();let lfill='';
function ldefaults(P,force){const R=P.reunat||{},d={x:P.xy?P.xy[0]:'',y:P.xy?P.xy[1]:'',leveys:R.leveys??'',paksuus:P.T??''};
for(const k in d){const i=$('lt_'+k);if(force||(!i.value&&document.activeElement!==i))i.value=d[k]===0?'':d[k]}}
$('lt').onchange=()=>{$('lt_anturi').value=$('lt').value==='kalibroi'?'tappi':'jyrsin'};
$('lreset').onclick=()=>{ldefaults(S.pidike||{},true)};
const PRESETS=[
 {n:'Tappiskannaus',t:'kalibroi',a:'tappi',pud:'0.4',prev:true,xs:true,pe:'',i:'Tappi (varsi alaspäin): pinta, Y-reunat, kulma ja leveys. Stopparipää edellisestä tappiajosta, koska stoppari on latan tasalla. Täytä leveys ja paksuus mikrometrillä.'},
 {n:'Pika-Z jyrsimellä',t:'pika',a:'jyrsin',pud:'',prev:true,xs:false,pe:'3',i:'Terä vaihdettu, latta paikallaan: keskikohdan Z ja kaksi tarkistuspistettä, noin 1 min.'},
 {n:'Pinta jyrsimellä',t:'pitka',a:'jyrsin',pud:'',prev:false,xs:false,pe:'3',i:'Koko pintaverkko (15 pistettä) ja G58 Z ilman edellisen ajon muotoa: kallistuksen ja tasaisuuden tarkistus.'},
 {n:'Pinta tapilla',t:'pitka',a:'tappi',pud:'',prev:false,xs:false,pe:'3',i:'Sama kuin edellä tapilla.'},
 {n:'Tarkistus (sama terä)',t:'tarkistus',a:'jyrsin',pud:'',prev:true,xs:false,pe:'',i:'Latta vaihdettu, terä sama: lyhyt haku odotetusta pinnasta (enintään 0,3 mm alle), pintaverkko ja vertailu edelliseen.'}];
$('presets').innerHTML=PRESETS.map((p,k)=>`<button data-pr="${k}">${p.n}</button>`).join(' ');
document.querySelectorAll('[data-pr]').forEach(b=>b.onclick=()=>{const p=PRESETS[+b.dataset.pr];
 $('lt').value=p.t;$('lt_anturi').value=p.a;$('lt_d').value='3.175';$('lt_pudotus').value=p.pud;$('lt_prev').checked=p.prev;$('lt_xsaved').checked=p.xs;
 $('lt_pituusero').value=p.pe;$('lt_z').value='';$('lt_toistot').value='';$('preset_info').textContent=p.n+': '+p.i+' Paina Probaa latta, kun asetukset ovat oikein.'});
$('lrun').onclick=()=>api({op:'latta',tila:$('lt').value,anturi:$('lt_anturi').value,d:lv('d'),leveys:lv('leveys'),paksuus:lv('paksuus'),z:lv('z'),pituusero:lv('pituusero'),x:lv('x'),y:lv('y'),toistot:lv('toistot'),kohdat:lv('kohdat'),pudotus:lv('pudotus'),ei_edellista:!$('lt_prev').checked,x_tallennettu:$('lt_xsaved').checked});
$('lstop').onclick=()=>api({op:'latta_stop'});$('lan').onclick=()=>api({op:'analyysi'});$('lsto').onclick=()=>api({op:'stoppari',paksuus:lv('paksuus')});$('ltas').onclick=()=>api({op:'tasaus',paksuus:lv('paksuus'),max:lv('max')});const la=t=>api({op:'latta_in',text:t});
$('lok').onclick=()=>la('');$('lk').onclick=()=>la('k');$('le').onclick=()=>la('e');$('lsend').onclick=()=>{la($('lans').value);$('lans').value=''};
const f=v=>v==null?'—':v.toFixed(3);
function render(){const s=S,idle=s.state==='Idle',ok=s.connected&&!s.busy;
$('state').textContent=s.connected?(s.busy?'Työ käynnissä':s.state):'Ei yhteyttä';$('conn').disabled=s.connected;$('port').disabled=s.connected;
if(!$('port').options.length||$('port').dataset.l!==s.ports.join()){$('port').dataset.l=s.ports.join();$('port').innerHTML=s.ports.map(p=>`<option>${p}</option>`).join('');const u=[...s.ports].reverse().find(p=>/usb|COM|ttyACM/i.test(p));if(u)$('port').value=u}if(s.connected)$('port').value=s.port;
$('wcs').textContent='Työkoordinaatit'+(s.wcs?' ('+s.wcs+')':'');
$('co').innerHTML=['X','Y','Z'].map((a,i)=>`<div><small>${a}</small><span>${f(s.w&&s.w[i])}</span><br><em>kone ${f(s.m&&s.m[i])}</em></div>`).join('');
$('lamp').className='lamp'+(s.contact?' on':'');$('rawst').textContent=s.raw?'GRBL: '+s.raw:'';$('w').checked=s.watch;$('lamp').querySelector('span').textContent=s.contact?'KONTAKTI':s.pin_seen?'Ei kontaktia':'Ei kontaktitietoa: ohjain ei raportoi anturia tilarivillä';
document.querySelectorAll('.act').forEach(b=>b.disabled=!ok);$('unlock').disabled=!s.connected||s.busy;$('p').disabled=$('a').disabled=$('r').disabled=!ok||!idle||s.contact;
document.querySelectorAll('[data-p]').forEach(i=>{if(document.activeElement!==i)i.value=s.p[i.dataset.p]});
const P=s.pidike||{},R=P.reunat||{};if(P.aika&&P.aika!==lfill){lfill=P.aika;ldefaults(P,false)}
$('pid').innerHTML=P.xy?[`Tallennettu ${P.aika} (${P.tera||'nimetön'}): G58 X${P.xy[0]} Y${P.xy[1]} Z${P.zc}, kulma ${P.rot??0}°`,
R.face!=null?`Stopparipää ${R.face}, ulottuma ${R.reach}${R.tappi?' (tappi Ø'+R.tappi+')':''}, leveys oletettu ${R.leveys}`:'',
R.sivut?'Leveys kohdissa: '+R.sivut.map(([x,w])=>`X${(x-P.xy[0]).toFixed(0)}: ${w}`).join('  '):'',
`Paksuus ${P.T??'—'}, pinnan kulmat FL FR BL BR ${(P.kulmat||[]).join(' ')}`,
(P.hudit||[]).length?'Hudit: '+P.hudit.join(' · '):'Ei huteja',
(P.huomiot||[]).length?'Huomiot: '+P.huomiot.join(' · '):'',
s.param&&s.param.ajot?`Hakuparametrit ${s.param.ajot.length} ajosta: toistot ${s.param.toistot??'—'}, verkon haarukka ${s.param.verkko_haarukka??'—'}, reunan haarukka ${s.param.reuna_haarukka??'—'}`:''].filter(Boolean).map(t=>t.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))).join('<br>'):'Ei tallennettua tilaa: aja ensin skannaus (kalibroi).';
$('lt_toistot').placeholder=s.param&&s.param.toistot?'auto '+s.param.toistot:'auto 3';$('lrun').disabled=!s.connected||s.busy||s.latta_ajo;$('lstop').disabled=!s.latta_ajo;$('lprompt').style.display=s.prompt?'block':'none';$('lpt').textContent=s.prompt;
const b=$('banner');const al=/^Alarm/.test(s.state),ho=/^Hold/.test(s.state);b.style.display=(s.reset||al||ho)?'block':'none';b.textContent=ho?'Kone on syötönpidossa (Hold). Jatka (~) ajaa mahdollisen keskeytetyn liikkeen loppuun.':al?'Kone on alarm-tilassa. Tarkista tilanne ja vapauta $X:llä.':'GRBL käynnistyi uudelleen, kun portti avattiin. Konekoordinaatit ovat voineet nollautua, tarkista sijainti ja nolla.';
if(s.msgs.length!==lastMsgs||s.msgs.at(-1)!==$('msgs').dataset.l){lastMsgs=s.msgs.length;$('msgs').dataset.l=s.msgs.at(-1)||'';$('msgs').textContent=s.msgs.join('\n');$('msgs').scrollTop=1e9}
$('logname').textContent='Mittaukset · '+s.log;
if(s.rows.length!==lastRows){lastRows=s.rows.length;const R=[...s.rows].reverse();const esc=t=>t.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));
$('rows').innerHTML=R.map(r=>`<tr><td>${r.aika.slice(11)} ${esc(r.nimi)}</td><td>${esc(r.tapa)}</td><td>${r.WX}</td><td>${r.WY}</td><td>${r.WZ}</td><td>${r.MZ}</td></tr>`).join('');
const L=R[0];if(L&&L.nimi){const z=s.rows.filter(r=>r.nimi===L.nimi).map(r=>+r.WZ);const m=z.reduce((a,b)=>a+b,0)/z.length;const sd=z.length>1?Math.sqrt(z.reduce((a,b)=>a+(b-m)**2,0)/(z.length-1)):0;
$('stats').textContent=`${L.nimi}: ${z.length} mittausta, Z-keskiarvo ${m.toFixed(4)}, vaihteluväli ${(Math.max(...z)-Math.min(...z)).toFixed(4)}, hajonta ${sd.toFixed(4)}`}else $('stats').textContent=''}}
async function tick(){try{S=await(await fetch('/state')).json();render()}catch(e){$('state').textContent='Palvelin ei vastaa'}setTimeout(tick,200)}tick();
</script></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default="probe_loki.csv")
    ap.add_argument("--http", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    host = f"127.0.0.1:{a.http}"
    srv = ThreadingHTTPServer(("127.0.0.1", a.http), handler(Machine(a.log), host))
    print(f"Probe-loki: http://{host}  (lopetus Ctrl-C)")
    if not a.no_browser:
        webbrowser.open(f"http://{host}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
