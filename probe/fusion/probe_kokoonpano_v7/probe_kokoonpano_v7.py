# Fusion 360 -skripti: kytkinproben paa v7 kokoonpanona (13.11.2026).
# v7: varren johdinurat alhaalta (juotettu kytkin), helma 6; pidin kierre 9 + kartio O6,5, avainvali 10.
# Komponentit: kytkinvarsi v7 (teras-tappi), karkipidin v7, alukarki v6, teras-tappi O3,175,
# tact-kytkin 4x3x2. Mitat: kytkinvarsi_v7.py ja karkipidin_v7.py (oletusarvot).
# Kierteet M14x1.5 ovat nimellismitoissa kosmeettisina (tulostusvarat 0,2 ovat generaattoreissa).
# Ajo: Utilities > Scripts and Add-ins > + (tama kansio) > Run.
# Tulos: uusi dokumentti, STEP-tiedostot tahan kansioon ja loki probe_kokoonpano_v7.log.
#
# Koordinaatisto (kokoonpano = varren koordinaatisto): Z = akseli, Z0 = varren paan alapinta,
# tappi +Z, karki -Z. Painike Z -0,3, karjen kauluksen ylapinta Z -0,5 (rako VALI = 0,2).

import math
import os
import sys
import traceback

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "alukarki_v6"))
import alukarki_v6 as karki  # noqa: E402

CM = 0.1
VALI = 0.2                      # kauluksen ylapinta -> painike

# varsi v7
D_PAA, H_PAA, HELMA = 18.0, 10.0, 6.0
M_D, M_P = 14.0, 1.5
D1 = M_D - 1.0825 * M_P         # sisakierteen pienin halkaisija 12,376
SW = (4.0, 3.0, 2.0)            # kytkin X Y korkeus
NAPPI, ULKONEMA, VALYS, JALKA = 0.5, 0.3, 0.2, 0.8
JOHDIN, PURISTUS = 0.9, 0.05          # johdinuran leveys, johdin painaa jalkaa
REIKA, D_TAPPI, L_TAPPI_ULOS = 3.35, 3.175, 16.0
# pidin v7
P_KIERRE_PIT, KARTIO_PIT, PAA_D, AVAINVALI = 9.0, 6.0, 6.5, 10.0
KAULUS_VALYS, KAULUS_YLI = 0.2, 0.5
OHJAIN_D, OHJAIN_L, VAPAA_D = 3.1, 6.0, 3.6

log_lines = []


def log(s):
    log_lines.append(s)


def P(sk, r, z, y=0.0):
    return sk.modelToSketchSpace(adsk.core.Point3D.create(r * CM, y * CM, z * CM))


def revolve(comp, name, pts, op, bodies=None, arc=None):
    """Pyorahdys Z-akselin ympari. pts = suljettu monikulmio (r, z); arc = (alku, keski, loppu)."""
    sk = comp.sketches.add(comp.xZConstructionPlane)
    sk.name = name
    L = sk.sketchCurves.sketchLines
    ax = L.addByTwoPoints(P(sk, 0, -80), P(sk, 0, 80))
    ax.isConstruction = True
    seq = list(pts) + [pts[0]]
    for a, b in zip(seq[:-1], seq[1:]):
        if arc and a == arc[0] and b == arc[2]:
            sk.sketchCurves.sketchArcs.addByThreePoints(P(sk, *arc[0]), P(sk, *arc[1]), P(sk, *arc[2]))
        else:
            L.addByTwoPoints(P(sk, *a), P(sk, *b))
    revs = comp.features.revolveFeatures
    inp = revs.createInput(sk.profiles.item(0), ax, op)
    inp.setAngleExtent(False, adsk.core.ValueInput.createByString("360 deg"))
    if bodies:
        inp.participantBodies = bodies
    f = revs.add(inp)
    f.name = name
    return f


def extrude(comp, name, sk, z0, h, op, bodies=None, profiles=None):
    ex = comp.features.extrudeFeatures
    if profiles is None:
        profiles = adsk.core.ObjectCollection.create()
        for i in range(sk.profiles.count):
            profiles.add(sk.profiles.item(i))
    inp = ex.createInput(profiles, op)
    if z0:
        inp.startExtent = adsk.fusion.OffsetStartDefinition.create(adsk.core.ValueInput.createByReal(z0 * CM))
    inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(h * CM))
    if bodies:
        inp.participantBodies = bodies
    f = ex.add(inp)
    f.name = name
    return f


def box(comp, name, x0, y0, x1, y1, z0, z1, op, bodies=None):
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = name
    sk.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(x0 * CM, y0 * CM, 0), adsk.core.Point3D.create(x1 * CM, y1 * CM, 0))
    return extrude(comp, name, sk, z0, z1 - z0, op, bodies)


def thread(comp, body, r_mm, internal, cls):
    faces = [f for f in body.faces
             if f.geometry.surfaceType == adsk.core.SurfaceTypes.CylinderSurfaceType
             and abs(f.geometry.radius - r_mm * CM) < 1e-4]
    if not faces:
        log(f"kierre: ei lieriopintaa r {r_mm}")
        return
    tf = comp.features.threadFeatures
    try:
        info = tf.createThreadInfo(internal, "ISO Metric profile", f"M{M_D:g}x{M_P:g}", cls)
        face = max(faces, key=lambda f: f.area)
        inp = tf.createInput(face, info)
        inp.isFullLength = True
        inp.isModeled = False
        tf.add(inp)
        log(f"kierre M{M_D:g}x{M_P:g} {cls} ({'sisa' if internal else 'ulko'}) ok")
    except Exception as e:
        log(f"kierre epaonnistui: {e}")


def new_comp(root, name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = name
    return occ


NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation


def tee_karki(comp):
    pts, arc, _ = karki.profiili()
    pts = list(pts) + [arc[2]]
    f = revolve(comp, "pyorahdys", pts, NEW, arc=arc)
    b = f.bodies.item(0)
    b.name = "alukarki_v6"
    return b


def tee_pidin(comp):
    """Z0 = pitimen ylapinta."""
    r = M_D / 2
    chf = M_P * 0.6
    zb = -P_KIERRE_PIT - KARTIO_PIT
    r_top = (M_D - 1.2269 * M_P) / 2          # ulkokierteen pohja d3
    f = revolve(comp, "kierre ja kartio", [(0, 0), (r - chf, 0), (r, -chf), (r, -P_KIERRE_PIT),
                                            (r_top, -P_KIERRE_PIT), (PAA_D / 2, zb), (0, zb)], NEW)
    b = f.bodies.item(0)
    b.name = "karkipidin_v7"
    for s in (-1, 1):
        x0, x1 = s * AVAINVALI / 2, s * (r + 1)
        box(comp, "avainpinta", min(x0, x1), -r - 1, max(x0, x1), r + 1, zb - 0.01, -P_KIERRE_PIT, CUT, [b])
    # sisapuoli: kauluskolo, 90-kartioistukka, vapaa reika, ohjausreika O3,1 alapaassa
    dk, hk, vv = karki.D_KAULUS, karki.H_KAULUS, karki.VIISTE
    rk = dk / 2 + KAULUS_VALYS
    zcb = KAULUS_YLI - hk
    dp = dk / 2 - vv - rk - zcb
    cone_h = rk - VAPAA_D / 2
    zo = zb + OHJAIN_L
    revolve(comp, "sisapuoli", [
        (0, 0.1), (rk, 0.1), (rk, -dp), (VAPAA_D / 2, -dp - cone_h), (VAPAA_D / 2, zo),
        (OHJAIN_D / 2, zo), (OHJAIN_D / 2, zb + 0.4), (OHJAIN_D / 2 + 0.4, zb - 0.01), (0, zb - 0.01)], CUT, [b])
    thread(comp, b, r, False, "6g")
    log(f"pidin: pituus {-zb:g}, kierre {P_KIERRE_PIT:g}, kartio O{PAA_D:g}, kauluksen alapinta Z {zcb:.2f}, "
        f"ohjain O{OHJAIN_D} Z {zb:g}..{zo:g}")
    return b, zcb


def tee_varsi(comp):
    """Z0 = paan alapinta."""
    R = D_PAA / 2
    f = revolve(comp, "runko", [(0, -HELMA), (R - 0.5, -HELMA), (R, -HELMA + 0.5), (R, H_PAA), (0, H_PAA)], NEW)
    b = f.bodies.item(0)
    b.name = "kytkinvarsi_v7"
    chf = M_P * 0.6
    rmax = M_D / 2
    revolve(comp, "helman kierreaukko", [
        (0, -HELMA - 0.1), (rmax + chf + 0.1, -HELMA - 0.1), (D1 / 2, -HELMA + rmax + chf - D1 / 2),
        (D1 / 2, 0), (0, 0)], CUT, [b])
    sx, sy, sh = SW
    v = VALYS
    pocket = sh - ULKONEMA
    box(comp, "kytkintasku", -sx / 2 - JALKA - v, -sy / 2 - v, sx / 2 + JALKA + v, sy / 2 + v, 0, pocket, CUT, [b])
    xw = sx / 2 + JALKA / 2
    zw = pocket - PURISTUS + 0.7 - JOHDIN / 2   # uran puoliympyran keskio
    w = JOHDIN
    planes = comp.constructionPlanes
    for s in (-1, 1):
        x = s * xw
        pin = planes.createInput()
        pin.setByOffset(comp.yZConstructionPlane, adsk.core.ValueInput.createByReal(x * CM))
        pl = planes.add(pin)
        sk = comp.sketches.add(pl)
        sk.name = "johdinura"

        def Q(y, z):
            return sk.modelToSketchSpace(adsk.core.Point3D.create(x * CM, y * CM, z * CM))
        y0, y1 = sy / 2 + v - 0.01, R + 1
        zt = zw + w / 2                      # uran katto = johtimen ylapinta (STL:ssa puoliympyra)
        L = sk.sketchCurves.sketchLines
        c = [Q(y0, -0.01), Q(y1, -0.01), Q(y1, zt), Q(y0, zt)]
        for k in range(4):
            L.addByTwoPoints(c[k], c[(k + 1) % 4])
        ex = comp.features.extrudeFeatures
        best = sk.profiles.item(0)
        inp = ex.createInput(best, CUT)
        inp.setSymmetricExtent(adsk.core.ValueInput.createByReal(w * CM), True)
        inp.participantBodies = [b]
        ex.add(inp).name = "johdinura"
        box(comp, "helman lovi", x - w / 2, D1 / 2 - 0.5, x + w / 2, R + 1, -HELMA - 0.01, 0.01, CUT, [b])
    zr = zw + JOHDIN / 2 + 0.35
    rr = REIKA / 2
    revolve(comp, "tapin reika", [(0, zr), (rr, zr), (rr, H_PAA - 0.4), (rr + 0.4, H_PAA + 0.01),
                                  (0, H_PAA + 0.01)], CUT, [b])
    thread(comp, b, D1 / 2, True, "6H")
    log(f"varsi: tasku {sx + 2 * (JALKA + v):.2f} x {sy + 2 * v:.2f} x {pocket:.2f}, johtimet X +-{xw:.2f} "
        f"Z {zw:.2f} (urat O{JOHDIN} alhaalta +Y:hen, helman lovet), tapin reika O{REIKA} pohja Z {zr:.2f}")
    return b, zr


def tee_tappi(comp, z0):
    L = H_PAA + L_TAPPI_ULOS - z0
    f = revolve(comp, "tappi", [(0, 0), (D_TAPPI / 2, 0), (D_TAPPI / 2, L), (0, L)], NEW)
    f.bodies.item(0).name = "tappi_O3175"
    return L


def tee_kytkin(comp):
    sx, sy, sh = SW
    body = sh - NAPPI
    z_nappi = -ULKONEMA
    b = box(comp, "runko", -sx / 2, -sy / 2, sx / 2, sy / 2, z_nappi + NAPPI, z_nappi + sh, NEW).bodies.item(0)
    b.name = "tact_4x3x2"
    revolve(comp, "painike", [(0, z_nappi), (0.75, z_nappi), (0.75, z_nappi + NAPPI + 0.01),
                              (0, z_nappi + NAPPI + 0.01)], JOIN, [b])
    for s in (-1, 1):
        x0, x1 = s * sx / 2, s * (sx / 2 + JALKA)
        box(comp, "jalka", min(x0, x1), -0.5, max(x0, x1), 0.5, z_nappi + sh - 0.2, z_nappi + sh, JOIN, [b])
    return body


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        root = design.rootComponent
        # juurikomponentin nimi = dokumentin nimi (asetetaan tallennettaessa)

        o_varsi = new_comp(root, "kytkinvarsi_v7")
        _, z_reika = tee_varsi(o_varsi.component)
        o_kytkin = new_comp(root, "tact_kytkin")
        tee_kytkin(o_kytkin.component)
        o_tappi = new_comp(root, "tappi")
        L_tappi = tee_tappi(o_tappi.component, z_reika)
        o_pidin = new_comp(root, "karkipidin_v7")
        _, zcb = tee_pidin(o_pidin.component)
        o_karki = new_comp(root, "alukarki_v6")
        b_karki = tee_karki(o_karki.component)
        try:
            mat = app.materialLibraries.itemByName("Fusion Material Library").materials.itemByName("Aluminum 6061")
            if mat:
                b_karki.material = mat
        except Exception:
            pass

        # sijoitus: kauluksen ylapinta = painike - VALI
        z_kaulus_yla = -ULKONEMA - VALI
        z_pidin = z_kaulus_yla - (zcb + karki.H_KAULUS)
        z_karki = z_pidin + zcb

        def move(occ, z):
            m = adsk.core.Matrix3D.create()
            m.translation = adsk.core.Vector3D.create(0, 0, z * CM)
            occ.transform = m

        move(o_tappi, z_reika)
        move(o_pidin, z_pidin)
        move(o_karki, z_karki)
        try:
            design.snapshots.add()
        except Exception:
            pass
        log(f"sijoitus: tappi Z {z_reika:.2f} (pituus {L_tappi:.2f}), pidin ylapinta Z {z_pidin:.2f}, "
            f"karjen kaulus Z {z_karki:.2f}..{z_kaulus_yla:.2f}, karjen paa Z {z_karki - karki.L_KARKI:.2f}")
        ote = min(0.0, z_pidin) - max(-HELMA, z_pidin - P_KIERRE_PIT)
        log(f"pitimen kierre helmassa {ote:.2f} mm (pidin Z {z_pidin - P_KIERRE_PIT:.2f}..{z_pidin:.2f}, "
            f"helma Z {-HELMA:g}..0), lukitusmutterille {P_KIERRE_PIT - ote:.2f} mm")

        em = design.exportManager
        for name, comp in [("probe_kokoonpano_v7", root), ("kytkinvarsi_v7", o_varsi.component),
                           ("karkipidin_v7", o_pidin.component), ("alukarki_v6", o_karki.component)]:
            path = os.path.join(HERE, name + ".step")
            em.execute(em.createSTEPExportOptions(path, comp))
            log(f"STEP {path}")
        app.activeViewport.fit()
    except Exception:
        log("VIRHE:\n" + traceback.format_exc())
        if ui:
            ui.messageBox("Virhe:\n" + traceback.format_exc())
    finally:
        with open(os.path.join(HERE, "probe_kokoonpano_v7.log"), "w") as f:
            f.write("\n".join(log_lines) + "\n")
