"""Entry script: new design -> GrBuild7.build -> GrCheck7.check -> save .f3d + report next to this file."""
import adsk.core, adsk.fusion, traceback, os, sys, importlib

HERE = os.path.dirname(os.path.realpath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import gr_gear, GrBuild7, GrCheck7


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        for m in (gr_gear, GrBuild7, GrCheck7):   # pick up edits without restarting Fusion
            importlib.reload(m)
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        msg, _ = GrBuild7.build(app)
        chk = GrCheck7.check(app)

        f3d = os.path.join(HERE, "gripper_r7.f3d")
        em = adsk.fusion.Design.cast(app.activeProduct).exportManager
        em.execute(em.createFusionArchiveExportOptions(f3d))

        # STL per printable body (everything not REF), mm, high refinement
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        stl_dir = os.path.join(HERE, "stl_r7"); os.makedirs(stl_dir, exist_ok=True)
        root = design.rootComponent; stl = []
        for i in range(root.bRepBodies.count):
            b = root.bRepBodies.item(i)
            if b.name.startswith("REF") or not b.isSolid:
                continue
            p = os.path.join(stl_dir, b.name.replace(" ", "_") + ".stl")
            o = em.createSTLExportOptions(b, p)
            o.isBinaryFormat = True
            o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
            o.sendToPrintUtility = False
            em.execute(o); stl.append(b.name)
        msg += f"\nSTL ({len(stl)}): " + ", ".join(stl)

        rpt = os.path.join(HERE, "gripper_r7_report.txt")
        with open(rpt, "w", encoding="utf-8") as f:
            f.write(msg + "\n\n---- check ----\n" + chk + "\n")

        ui.messageBox(f"Saved:\n{f3d}\n{rpt}\n{stl_dir}\n\n" + "\n".join(msg.splitlines()[-2:]))
    except Exception:
        ui.messageBox(traceback.format_exc())
