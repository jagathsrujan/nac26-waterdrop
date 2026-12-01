"""Export the mass items of rev B for the CG and release analyses (data only; the numbers are computed in MATLAB).

    python analysis/cg/export_masses.py      ->  analysis/cg/mass_items.json

Method = analysis/optimisation/p2_cg.py (the method behind KEY_NUMBERS.md): every body of
aircraft/model/check/bodies.json at the centre of its bounding box, the PETG join bodies tagged as steel re-massed
at PETG 1.27 g/cm3, the electronics placeholders at their catalogue masses (FIXED), jigs left out, and the film /
glue / lamination-glue lines of mass_summary.py put at the centroid of their assembly. Each item also carries its
bounding-box size so MATLAB can add the box's own pitch inertia. The pod side outline (bal_params PLAN / TOP /
BOTTOM) and the battery slide range are exported for the CG diagram.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "aircraft", "lib"))
import paths  # noqa: E402
paths.setup(os.path.join(REPO, "analysis", "optimisation"))
import p2_cg  # noqa: E402
from revb_params import BP, FP, RP  # noqa: E402


def items():
    out = []
    for b in p2_cg.B:
        bb = b["bb"]
        m = b["mass_g"]
        if b["material"] == "Steel" and b["name"] in ("NOSE-RING", "SERVO-MOUNT"):
            m = b["vol_mm3"] * 1.27e-3
        if b["material"] == "Electronics (lumped)":
            if b["name"] not in p2_cg.FIXED:
                continue
            m = p2_cg.FIXED[b["name"]]
        top = b["path"].split("/")[0]
        if top.startswith("Jigs") or "Jigs" in b["path"]:
            continue
        out.append(dict(name=b["name"], group=top, path=b["path"], material=b["material"], m=m,
                        x=0.5 * (bb[0] + bb[1]), y=0.5 * (bb[2] + bb[3]), z=0.5 * (bb[4] + bb[5]),
                        dx=bb[1] - bb[0], dy=bb[3] - bb[2], dz=bb[5] - bb[4]))
    # film / glue lines at the centroid of their assembly (as p2_cg.empty)
    for g, v in p2_cg.EXTRA.items():
        gi = [i for i in out if i["group"] == g]
        mg = sum(i["m"] for i in gi)
        xc = sum(i["m"] * i["x"] for i in gi) / mg
        zc = sum(i["m"] * i["z"] for i in gi) / mg
        out.append(dict(name="film+glue " + g, group=g, path=g, material="film / glue (estimate)", m=v,
                        x=xc, y=0.0, z=zc, dx=0.0, dy=0.0, dz=0.0))
    return out


def main():
    it = items()
    tot, mx, mz, _ = p2_cg.empty()
    bat = [i for i in it if i["name"] == "BATTERY"][0]
    data = dict(
        generated_by="analysis/cg/export_masses.py (method: analysis/optimisation/p2_cg.py)",
        note="masses are design-density / catalogue estimates, not weighed",
        check_p2_cg=dict(empty_g=tot, x_cg=mx / tot, z_cg=mz / tot),
        items=it,
        battery=dict(m=p2_cg.FIXED["BATTERY"], x_now=bat["x"],
                     slide_range_x_bal_params=list(BP.BATT_XC_RANGE), slide_range_x_fus_params=list(FP.BATT_XC_RANGE),
                     size_mm=list(FP.BATT)),
        receiver=dict(m=p2_cg.FIXED["RECEIVER"]),
        pod_outline=dict(top=[list(p) for p in BP.TOP], bottom=[list(p) for p in BP.BOTTOM],
                         plan=[list(p) for p in BP.PLAN], x_front=BP.X_FRONT, x_end=BP.X_END,
                         hatch_x=list(BP.HATCH_X), floor_hole=list(RP.FLOOR_HOLE_RECT)),
        airfoil_dat=os.path.relpath(paths.AIRFOIL_DAT, REPO).replace("\\", "/"),
        wing=dict(chord=280.0, incidence_deg=3.0, le_x=0.0),
    )
    with open(os.path.join(HERE, "mass_items.json"), "w") as f:
        json.dump(data, f, indent=1)
    print("mass_items.json: %d items, empty %.1f g, CG X %.1f Z %.1f" % (len(it), tot, mx / tot, mz / tot))


if __name__ == "__main__":
    main()
