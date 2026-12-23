#!/usr/bin/env python3
# Probe-tulon tila ilman liikettä anturilla (11.11.2026): GRBL ei näytä Pn:P:tä, joten tila kysytään
# G38.3:lla ±0,005 mm Z:ssä. ALARM:4 = tulo jo aktiivinen (kytkin kiinni), PRB:..:0 = auki.
# Liikkeet vuorotellen ylös ja alas, lopuksi takaisin lähtö-Z:hen.
#   python3 kytkin_tila.py [sekunnit=20]
import sys, time
from pidike_probaus import M, Stop, check_offsets
from probe_loki import list_ports

T = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
m = M(next(p for p in list_ports() if "usb" in p.lower()), time.strftime("%Y-%m-%d %H:%M:%S") + " kytkin_tila")
try:
    check_offsets(m); m.send("G21"); m.send("G90")
    z0 = m.mpos()[2]
    print(f"Lähtö Z {z0:.3f}. Painele nappia {T:.0f} s ajan.", flush=True)
    t0, prev, step, n_on, n = time.time(), None, 0.005, 0, 0
    while time.time() - t0 < T:
        m.send("G91")
        out, last = m.send(f"G38.3 Z{step:.3f} F100", ok_alarm=True)
        m.g.cmd("G90")
        if last.startswith("ALARM:4"):
            m.drain(); m.g.cmd("$X"); m.drain(); m.g.cmd("G90")
            st = "KIINNI"
        elif last == "ok":
            m.g.wait_idle()
            prb = next((s for s in out if s.startswith("[PRB:")), "")
            st = "KIINNI (liikkeen aikana)" if prb.rstrip("]").endswith(":1") else "auki"
            step = -step
        else:
            raise Stop(f"G38.3 -> {last}")
        n += 1; n_on += st != "auki"
        time.sleep(0.15)                     # harvemmin: vähemmän rätinää moottoreista
        if st != prev:
            print(f"  {time.time() - t0:5.1f} s  {st}", flush=True); prev = st
    m.go(z=z0)
    print(f"Kyselyjä {n}, kiinni {n_on}. Z palautettu {m.mpos()[2]:.3f}.")
except Stop as e:
    try:
        m.g.cmd("$X"); m.g.cmd("G90"); m.go(z=z0)
    except Exception:
        pass
    sys.exit(f"KESKEYTETTY: {e}")
