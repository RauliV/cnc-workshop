#!/usr/bin/env python3
# Probe logger for GRBL: beeps on contact and saves X, Y, Z (machine and work) to a CSV file.
# Usage: python3 probe_loki.py [--port /dev/cu.usbserial-X] [--log file.csv]
# Close Candle first, only one program can hold the serial port.
import argparse, csv, glob, os, re, select, statistics, subprocess, sys, time

WINDOWS = sys.platform == "win32"
try:
    import serial, serial.tools.list_ports
except ImportError:
    serial = None
    if WINDOWS:
        sys.exit("Windowsilla tarvitaan pyserial: py -m pip install pyserial")
if not WINDOWS:
    import contextlib, errno, fcntl, termios

HELP = """Komennot:
  p [nimi]      probaa G38.2:lla tästä XY-kohdasta, kirjaa tuloksen ja nostaa
  r N [nimi]    probaa N kertaa samasta kohdasta, näyttää vaihteluvälin ja hajonnan
  a [nimi]      askeltava probaus: askel, odotus, kontaktin tarkistus
  w [nimi]      vahti: piippaa ja kirjaa, kun kontakti tulee (lopetus Enterillä)
  s             näytä tila ja koordinaatit
  h             tämä ohje
  q             lopeta
Muu rivi lähetetään sellaisenaan GRBL:lle, esim. G0 X10 tai $X. Ctrl-C = syötönpito (!)."""


def list_ports():
    """USB serial ports only when there are any: Bluetooth COM ports never answer GRBL."""
    if serial:
        ports = serial.tools.list_ports.comports()
        usb = sorted(p.device for p in ports if p.vid is not None)
        return usb or sorted(p.device for p in ports)
    ports = sorted(glob.glob("/dev/cu.*") + glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))
    usb = [p for p in ports if re.search(r"usb|ACM", p, re.I)]
    return usb or ports


class Grbl:
    def __init__(self, port):
        self.ser = None
        if serial:
            self.ser = serial.Serial()
            self.ser.port, self.ser.baudrate, self.ser.timeout = port, 115200, 0.05
            self.ser.dtr = self.ser.rts = False     # avoids the reset on connect where the driver allows it
            self.ser.open()
        else:
            busy = f"Portti {port} on jo toisen ohjelman käytössä (probe_ui.py, probe_loki.py, pidike_probaus.py tai Candle). Sulje se ensin."
            try:
                self.fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            except OSError as e:
                sys.exit(busy if e.errno == errno.EBUSY else f"Porttia {port} ei voi avata: {e}")
            try:
                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)   # toinen omista ohjelmista ei saa samaa porttia
            except OSError:
                os.close(self.fd)
                sys.exit(busy)
            with contextlib.suppress(AttributeError, OSError):
                fcntl.ioctl(self.fd, termios.TIOCEXCL)            # myöhemmin käynnistetty Candle saa EBUSY
            t = termios.tcgetattr(self.fd)
            t[0] = t[1] = t[3] = 0
            t[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
            t[4] = t[5] = termios.B115200
            termios.tcsetattr(self.fd, termios.TCSANOW, t)
        self.buf = b""
        self.reset_seen = False

    def close(self):
        if self.ser:
            self.ser.close()
        else:
            os.close(self.fd)          # vapauttaa myös flock-lukon

    def write(self, data):
        if self.ser:
            self.ser.write(data)
        else:
            os.write(self.fd, data)

    def read_some(self, timeout):
        if self.ser:
            return self.ser.read(self.ser.in_waiting or 1)
        if not select.select([self.fd], [], [], timeout)[0]:
            return b""
        try:
            return os.read(self.fd, 4096)
        except BlockingIOError:      # select ilmoitti dataa, mutta toinen lukija ehti ensin
            return b""

    def line(self, timeout):
        end = time.time() + timeout
        while b"\n" not in self.buf:
            left = end - time.time()
            if left <= 0:
                return None
            self.buf += self.read_some(left)
        raw, self.buf = self.buf.split(b"\n", 1)
        s = raw.decode(errors="replace").strip()
        if s.startswith("Grbl "):
            self.reset_seen = True
        return s

    def cmd(self, gcode, timeout=5):
        """Send a line, return (all reply lines, last line = ok / error / ALARM)."""
        self.write(gcode.encode() + b"\n")
        out = []
        end = time.time() + timeout
        while time.time() < end:
            s = self.line(end - time.time())
            if s is None:
                break
            if s:
                out.append(s)
            if s == "ok" or s.startswith("error") or s.startswith("ALARM"):
                return out, s
        return out, "timeout"

    def status(self):
        other = []
        for _ in range(3):              # a lone ? is sometimes dropped, ask again
            self.write(b"?")
            end = time.time() + 0.7
            while time.time() < end:
                s = self.line(end - time.time())
                if s and s.startswith("<"):
                    return s
                if s:
                    other.append(s)
        got = f" (tuli vain: {' | '.join(other[-3:])})" if other else ""
        raise RuntimeError("GRBL ei vastaa tilakyselyyn" + got)

    def wait_idle(self, timeout=60):
        end = time.time() + timeout
        while time.time() < end:
            if self.status().startswith("<Idle"):
                return
            time.sleep(0.05)
        raise RuntimeError("kone ei palannut Idle-tilaan")


NUM = re.compile(r"-?\d+\.\d{3}$")     # GRBL antaa aina kolme desimaalia ($13=0)


def triple(s):
    """Kolme lukua pilkuin eroteltuna. Sarjaportti pudottaa välillä merkkejä (esim. '1.17.162'):
    vioittunut rivi -> RuntimeError, jonka kutsuja ohittaa ja kysyy uudelleen."""
    v = s.split(",")[:3]
    if len(v) < 3 or not all(NUM.match(x.strip()) for x in v):
        raise RuntimeError(f"vioittunut lukema: {s!r}")
    return [float(x) for x in v]


def offsets(g):
    """Total work offset of the active coordinate system: G5x + G92 + TLO."""
    lines, _ = g.cmd("$#")
    table = {}
    for s in lines:
        m = re.match(r"\[(G5\d|G28|G30|G92|TLO):([^\]:]+)", s)
        if m:
            table[m.group(1)] = m.group(2)
    lines, _ = g.cmd("$G")
    wcs = "G54"
    for s in lines:
        m = re.search(r"\b(G5[4-9])\b", s)
        if m:
            wcs = m.group(1)
    off = [a + b for a, b in zip(triple(table[wcs]), triple(table["G92"]))]
    off[2] += float(table.get("TLO", "0"))
    return wcs, off


def parse_status(g, s):
    pos = re.search(r"MPos:([^|>]+)", s)
    pins = re.search(r"Pn:([A-Z]+)", s)
    contact = bool(pins and "P" in pins.group(1))
    if pos:
        return triple(pos.group(1)), contact
    work = triple(re.search(r"WPos:([^|>]+)", s).group(1))
    return [w + o for w, o in zip(work, offsets(g)[1])], contact


def beep(ok=True):
    if WINDOWS:
        import winsound
        winsound.Beep(1500 if ok else 400, 200)
    elif sys.platform == "darwin":
        sound = "Glass" if ok else "Basso"
        subprocess.Popen(["afplay", f"/System/Library/Sounds/{sound}.aiff"])
    else:
        print("\a", end="", flush=True)


class Log:
    FIELDS = ["aika", "nimi", "tapa", "koordinaatisto", "MX", "MY", "MZ", "WX", "WY", "WZ"]

    def __init__(self, path):
        self.path = path
        if not os.path.exists(path):
            with open(path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(self.FIELDS)

    def add(self, g, name, how, m):
        wcs, off = offsets(g)
        w = [a - b for a, b in zip(m, off)]
        with open(self.path, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([time.strftime("%Y-%m-%d %H:%M:%S"), name, how, wcs]
                                   + [f"{v:.3f}" for v in m + w])
        print(f"  KONTAKTI  {wcs} X{w[0]:.3f} Y{w[1]:.3f} Z{w[2]:.3f}   (kone Z{m[2]:.3f})")
        return w


def lift(g, a):
    g.cmd(f"G91 G1 Z{a.lift} F100")
    g.cmd("G90")
    g.wait_idle()


def probe(g, log, a, name):
    if parse_status(g, g.status())[1]:
        print("  Anturi on jo kontaktissa, ei probata."); beep(False)
        return None
    g.cmd("G91")
    lines, last = g.cmd(f"G38.2 Z-{a.dist} F{a.feed}", timeout=a.dist / a.feed * 60 + 10)
    prb = next((s for s in lines if s.startswith("[PRB:")), None)
    if last != "ok" or not prb or not prb.rstrip("]").endswith(":1"):
        print(f"  Ei kontaktia: {last}. Tarvittaessa $X."); beep(False)
        return None
    g.cmd("G90")
    g.wait_idle()
    beep()
    m = triple(prb[5:].split(":")[0])
    w = log.add(g, name, "G38.2", m)
    lift(g, a)
    return w


def step_probe(g, log, a, name):
    """Short G38.3 steps with a pause between. The controller stops each step on contact itself,
    so this works also with firmware that never reports Pn:P in the status line."""
    moved = 0.0
    g.cmd("G91")
    try:
        while moved + a.step <= a.dist + 1e-9:
            lines, last = g.cmd(f"G38.3 Z-{a.step} F{a.feed}", timeout=a.step / a.feed * 60 + 10)
            prb = next((s for s in lines if s.startswith("[PRB:")), None)
            if last != "ok" or not prb:
                print(f"  GRBL: {last}. Tarvittaessa $X."); beep(False)
                return None
            g.wait_idle()
            moved += a.step
            if prb.rstrip("]").endswith(":1"):
                g.cmd("G90")
                beep()
                w = log.add(g, name, f"askel {a.step}", triple(prb[5:].split(":")[0]))
                lift(g, a)
                return w
            time.sleep(a.dwell)
        print(f"  Ei kontaktia {a.dist} mm:n matkalla."); beep(False)
        return None
    finally:
        g.cmd("G90")


def key_waiting():
    if WINDOWS:
        import msvcrt
        time.sleep(0.05)
        return msvcrt.kbhit()
    return bool(select.select([sys.stdin], [], [], 0.05)[0])


def watch(g, log, name):
    print("  Vahditaan kontaktia. Lopetus Enterillä.")
    prev = parse_status(g, g.status())[1]
    while not key_waiting():
        m, contact = parse_status(g, g.status())
        if contact and not prev:
            beep()
            log.add(g, name, "vahti", m)
        prev = contact
    sys.stdin.readline()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--log", default="probe_loki.csv")
    ap.add_argument("--dist", type=float, default=0.5, help="suurin probausmatka alaspäin, mm")
    ap.add_argument("--feed", type=float, default=2.0, help="probaussyöttö, mm/min")
    ap.add_argument("--lift", type=float, default=0.2, help="nosto kontaktin jälkeen, mm")
    ap.add_argument("--step", type=float, default=0.01, help="askel a-komennossa, mm")
    ap.add_argument("--dwell", type=float, default=0.3, help="odotus askelten välissä, s")
    a = ap.parse_args()
    if a.dist > 3:
        sys.exit("--dist on rajattu 3 mm:iin")
    ports = list_ports()
    port = a.port or next((p for p in ports if "usb" in p.lower() or "COM" in p), None)
    if not port:
        sys.exit("Sarjaporttia ei löytynyt. Onko kone kiinni ja Candle suljettu?")

    g = Grbl(port)
    time.sleep(2)
    while g.line(0.2) is not None:
        pass
    if g.reset_seen:
        print("HUOM: GRBL käynnistyi uudelleen, kun portti avattiin. Konekoordinaatit ovat voineet nollautua.")
        print("      Tarkista sijainti ja nolla ennen probausta.")
    log = Log(a.log)
    print(f"Portti {port}, loki {a.log}, matka {a.dist} mm, syöttö F{a.feed}")
    print(g.status())
    print(HELP)

    while True:
        try:
            parts = input("> ").strip().split(maxsplit=2)
            if not parts:
                continue
            c = parts[0]
            if c == "q":
                break
            elif c == "h":
                print(HELP)
            elif c == "s":
                print(g.status())
                wcs, off = offsets(g)
                m = parse_status(g, g.status())[0]
                print(f"  {wcs} X{m[0]-off[0]:.3f} Y{m[1]-off[1]:.3f} Z{m[2]-off[2]:.3f}")
            elif c == "p":
                probe(g, log, a, " ".join(parts[1:]))
            elif c == "a":
                step_probe(g, log, a, " ".join(parts[1:]))
            elif c == "w":
                watch(g, log, " ".join(parts[1:]))
            elif c == "r" and len(parts) > 1 and parts[1].isdigit():
                name = parts[2] if len(parts) > 2 else ""
                z = []
                for _ in range(int(parts[1])):
                    w = probe(g, log, a, name)
                    if w is None:
                        break
                    z.append(w[2])
                if len(z) > 1:
                    print(f"  {len(z)} mittausta: Z-vaihteluväli {max(z)-min(z):.4f}, hajonta {statistics.stdev(z):.4f}")
            else:
                print("\n".join(g.cmd(" ".join(parts))[0]))
                if c.upper() == "$X":     # a failed probe can leave G91 active
                    g.cmd("G90")
        except KeyboardInterrupt:
            g.write(b"!")
            print("\nSyötönpito. Jatka komennolla ~ tai tee Soft Reset, jos työ keskeytyy.")
        except RuntimeError as e:
            print(f"Virhe: {e}")
        except EOFError:
            break


if __name__ == "__main__":
    main()
