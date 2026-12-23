#!/usr/bin/env python3
"""Elgato Video Capturen tallenteesta 10x nopeutettu video jo nauhoituksen aikana (13.11.2026).

Elgato kirjoittaa nauhoituksen valiaikaiseksi .ts-tiedostoksi kansioon ~/Movies/.com.elgato.EVC_Temp
ja tyhjentaa kansion seuraavan nauhoituksen alussa (12.11. 3 h video havisi niin). Tama skripti
tekee .ts:sta 10 min palat (10x -> 1 min), ja kun tiedosto lakkaa kasvamasta, yhdistaa palat
yhdeksi mp4:ksi kansioon ~/Documents/Videot/Jyrsin (iCloud). Kuvaan poltetaan oikea kellonaika.

Kaytto: python3 elgato_timelapse.py [--kerroin 10] [--pala 600] [--ei-aanta]
Pysaytys Ctrl-C (valmiit palat jaavat kansioon _palat).
"""
import argparse, glob, json, os, shutil, subprocess, time

ap = argparse.ArgumentParser()
ap.add_argument("--kerroin", type=float, default=10.0)
ap.add_argument("--pala", type=float, default=600.0, help="lahdevideon palan pituus s")
ap.add_argument("--ei-aanta", action="store_true")
ap.add_argument("--hiljainen", type=float, default=90.0, help="s ilman kasvua = nauhoitus loppui")
ap.add_argument("--kohde", default=os.path.expanduser("~/Documents/Videot/Jyrsin"))
a = ap.parse_args()

TEMP = os.path.expanduser("~/Movies/.com.elgato.EVC_Temp")
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
os.makedirs(a.kohde, exist_ok=True)


def log(s):
    print(time.strftime("%H:%M:%S"), s, flush=True)


def kesto(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,start_time",
                        "-of", "json", path], capture_output=True, text=True)
    try:
        f = json.loads(r.stdout)["format"]
        return float(f["duration"])
    except Exception:
        return 0.0


def atempo(k):
    parts = []
    while k > 2.0:
        parts.append("atempo=2.0"); k /= 2.0
    parts.append(f"atempo={k:.4f}")
    return ",".join(parts)


def koodaa(src, s0, dur, epoch0, out):
    vf = (f"drawtext=fontfile={FONT}:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.5:x=10:y=h-34:"
          f"text='%{{pts\\:localtime\\:{epoch0 + s0:.0f}\\:%d.%m. %H.%M.%S}}  {a.kerroin:g}x',"
          f"setpts=PTS/{a.kerroin}")
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{s0:.2f}", "-t", f"{dur:.2f}", "-i", src,
           "-vf", vf, "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
           "-pix_fmt", "yuv420p"]
    cmd += ["-an"] if a.ei_aanta else ["-af", atempo(a.kerroin), "-c:a", "aac", "-b:a", "64k"]
    subprocess.run(cmd + [out], check=True)


def yhdista(palat, out):
    lst = out + ".txt"
    with open(lst, "w") as f:
        for p in palat:
            f.write(f"file '{p}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", "-movflags", "+faststart", out], check=True)
    os.remove(lst)


kasitelty = set()
log(f"odotetaan Elgaton nauhoitusta ({TEMP}) -> {a.kohde}")
while True:
    ts = [p for p in glob.glob(os.path.join(TEMP, "*.eyetv", "*.ts")) if p not in kasitelty]
    if not ts:
        time.sleep(15); continue
    src = max(ts, key=os.path.getmtime)
    st = os.stat(src)
    d0 = kesto(src)
    epoch0 = st.st_mtime - d0                       # nauhoituksen alku (arvio)
    nimi = time.strftime("jyrsin_%Y-%m-%d_%H%M", time.localtime(epoch0))
    paladir = os.path.join(a.kohde, "_palat", nimi)
    os.makedirs(paladir, exist_ok=True)
    palat, tehty = [], 0.0
    koko, muutos = st.st_size, time.time()
    log(f"nauhoitus {src} alkoi noin {time.strftime('%H.%M.%S', time.localtime(epoch0))}")
    while True:
        try:
            s = os.path.getsize(src)
        except FileNotFoundError:
            log("lahde havisi kesken!"); break
        if s != koko:
            koko, muutos = s, time.time()
        d = kesto(src)
        loppui = time.time() - muutos > a.hiljainen
        while d - tehty >= a.pala or (loppui and d - tehty > 1.0):
            dur = min(a.pala, d - tehty)
            out = os.path.join(paladir, f"pala_{len(palat):03d}.mp4")
            koodaa(src, tehty, dur, epoch0, out)
            palat.append(out); tehty += dur
            log(f"pala {len(palat)}: {tehty / 60:.1f} min lahteesta valmis")
        if loppui:
            break
        time.sleep(30)
    if palat:
        out = os.path.join(a.kohde, f"{nimi}_{a.kerroin:g}x.mp4")
        yhdista(palat, out)
        shutil.rmtree(paladir)
        log(f"VALMIS {out} ({os.path.getsize(out) / 1e6:.0f} Mt, lahde {tehty / 60:.1f} min)")
    kasitelty.add(src)
