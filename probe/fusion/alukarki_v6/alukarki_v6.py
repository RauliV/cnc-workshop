# Fusion 360 -skripti: kytkinproben alumiinikarki v6 (13.11.2026).
# Mitat: Alumiinikärki.md ja karkipidin_v6.py. Muuta mittoja alla ja aja uudelleen.
# Ajo: Utilities > Scripts and Add-ins > + (tama kansio) > Run.
# Tekee uuden dokumentin: pyorahdetty profiili (muokattava luonnos aikajanalla)
# ja vie STEP-tiedoston tahan kansioon (NX:aa varten).
#
# Koordinaatisto: Z = karjen akseli, Z0 = kauluksen alapinta, karki -Z:aan.

import math
import os
import traceback

try:                     # Fusionin ulkopuolella (kytkinkarki.py) vain profiili() tarvitaan
    import adsk.core
    import adsk.fusion
except ImportError:
    adsk = None

# ---- mitat, mm ----
D_KAULUS = 6.0      # kauluksen halkaisija
H_KAULUS = 1.5      # kauluksen paksuus
VIISTE = 0.6        # 45-viiste kauluksen alapinnan ulkoreunassa
D_VARSI = 3.0       # varren halkaisija
L_KARKI = 18.0      # kauluksen alapinnasta karjen paahan (varsi + kartio)
KARTIO = 60.0       # karjen kartion kokonaiskulma, astetta
R_PAA = 0.5         # karjen pyoristys
NIMI = "alukarki_v6"


def profiili():
    """Puoliprofiili (r, z) mm. Palauttaa suorat pisteet ja karjen kaaren."""
    half = math.radians(KARTIO / 2)
    r = D_VARSI / 2
    zc = -L_KARKI + R_PAA                      # karkipallon keskipiste
    apex = zc - R_PAA / math.sin(half)         # kartion karki (virtuaalinen)
    zs = apex + r / math.tan(half)             # kartion alku varressa
    t = (R_PAA * math.cos(half), zc - R_PAA * math.sin(half))   # tangenttipiste
    am = math.radians((-math.degrees(half) - 90) / 2)
    mid = (R_PAA * math.cos(am), zc + R_PAA * math.sin(am))
    end = (0.0, -L_KARKI)
    pts = [
        (0.0, H_KAULUS),
        (D_KAULUS / 2, H_KAULUS),
        (D_KAULUS / 2, VIISTE),
        (D_KAULUS / 2 - VIISTE, 0.0),
        (r, 0.0),
        (r, zs),
        t,
    ]
    return pts, (t, mid, end), zs


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        root = design.rootComponent

        pts, (t, mid, end), zs = profiili()
        cm = 0.1  # Fusionin API kayttaa senttimetreja

        sk = root.sketches.add(root.xZConstructionPlane)
        sk.name = NIMI + "_profiili"

        def P(rz):
            return sk.modelToSketchSpace(adsk.core.Point3D.create(rz[0] * cm, 0, rz[1] * cm))

        lines = sk.sketchCurves.sketchLines
        for a, b in zip(pts[:-1], pts[1:]):
            lines.addByTwoPoints(P(a), P(b))
        sk.sketchCurves.sketchArcs.addByThreePoints(P(t), P(mid), P(end))
        axis = lines.addByTwoPoints(P(end), P(pts[0]))   # akseli = profiilin sulkeva viiva

        prof = sk.profiles.item(0)
        revs = root.features.revolveFeatures
        inp = revs.createInput(prof, axis, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        inp.setAngleExtent(False, adsk.core.ValueInput.createByString("360 deg"))
        rev = revs.add(inp)
        body = rev.bodies.item(0)
        body.name = NIMI

        try:
            mat = app.materialLibraries.itemByName("Fusion Material Library") \
                .materials.itemByName("Aluminum 6061")
            if mat:
                body.material = mat
        except Exception:
            pass

        folder = os.path.dirname(os.path.abspath(__file__))
        step = os.path.join(folder, NIMI + ".step")
        em = design.exportManager
        em.execute(em.createSTEPExportOptions(step, root))

        vol = body.volume * 1000.0  # cm3 -> mm3
        ui.messageBox(
            f"{NIMI}: kaulus O{D_KAULUS:g} x {H_KAULUS:g}, viiste {VIISTE:g}, "
            f"varsi O{D_VARSI:g} (lierio {-zs:.2f}), kartio {KARTIO:g} + R{R_PAA:g}, "
            f"pituus {H_KAULUS + L_KARKI:g} mm\n"
            f"tilavuus {vol:.1f} mm3\nSTEP: {step}")
    except Exception:
        if ui:
            ui.messageBox("Virhe:\n" + traceback.format_exc())
