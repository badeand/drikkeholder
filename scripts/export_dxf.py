"""Export every object in the FreeCAD group 'Prints' to its own DXF file.

Run through scripts/export_dxf.sh, which starts FreeCAD's command-line
interpreter (freecadcmd) with this file. Settings come from environment
variables:

    FCSTD     path to Drikkeholder.FCStd
    OUT_DIR   folder for the DXF files (default: dxf/)
    GROUP     label of the group to export (default: Prints)

Each DXF is named after the object's label (gulv_2d.dxf, yttervegg_a.dxf, ...),
is in millimetres, and is moved so the part's lower-left corner is at 0,0.
Lines become LINE, circles and arcs become CIRCLE/ARC, and any other curve
is approximated by a POLYLINE. Everything is on the layer CUT.
"""

import math
import os
import sys

import FreeCAD as App

FCSTD = os.environ.get("FCSTD", "freecad/Drikkeholder.FCStd")
OUT_DIR = os.environ.get("OUT_DIR", "dxf")
GROUP = os.environ.get("GROUP", "Prints")

LAYER = "CUT"
CURVE_TOLERANCE = 0.01   # mm; max deviation when a curve is approximated


def log(msg):
    print(msg, flush=True)


def open_document(path):
    path = os.path.abspath(path)
    for doc in App.listDocuments().values():
        if os.path.abspath(doc.FileName) == path:
            return doc
    if not os.path.exists(path):
        sys.exit(f"Can't find {path}")
    return App.openDocument(path)


def safe_filename(label):
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in label)


class Dxf:
    """Minimal DXF (R12) writer: LINE, CIRCLE, ARC and POLYLINE."""

    def __init__(self):
        self.entities = []

    def _add(self, *pairs):
        self.entities.extend(pairs)

    def line(self, p1, p2):
        self._add((0, "LINE"), (8, LAYER),
                  (10, p1[0]), (20, p1[1]), (30, 0.0),
                  (11, p2[0]), (21, p2[1]), (31, 0.0))

    def circle(self, c, r):
        self._add((0, "CIRCLE"), (8, LAYER),
                  (10, c[0]), (20, c[1]), (30, 0.0), (40, r))

    def arc(self, c, r, start_deg, end_deg):
        self._add((0, "ARC"), (8, LAYER),
                  (10, c[0]), (20, c[1]), (30, 0.0), (40, r),
                  (50, start_deg % 360.0), (51, end_deg % 360.0))

    def polyline(self, pts):
        self._add((0, "POLYLINE"), (8, LAYER), (66, 1), (70, 0),
                  (10, 0.0), (20, 0.0), (30, 0.0))
        for p in pts:
            self._add((0, "VERTEX"), (8, LAYER),
                      (10, p[0]), (20, p[1]), (30, 0.0))
        self._add((0, "SEQEND"), (8, LAYER))

    def save(self, path):
        def fmt(code, value):
            if isinstance(value, float):
                value = f"{value:.6f}"
            return f"{code:>3}\n{value}\n"

        out = []
        out += [fmt(0, "SECTION"), fmt(2, "HEADER"),
                fmt(9, "$ACADVER"), fmt(1, "AC1009"),
                fmt(9, "$INSUNITS"), fmt(70, 4),       # millimetres
                fmt(9, "$MEASUREMENT"), fmt(70, 1),    # metric
                fmt(0, "ENDSEC")]
        out += [fmt(0, "SECTION"), fmt(2, "TABLES"),
                fmt(0, "TABLE"), fmt(2, "LAYER"), fmt(70, 1),
                fmt(0, "LAYER"), fmt(2, LAYER), fmt(70, 0),
                fmt(62, 1), fmt(6, "CONTINUOUS"),
                fmt(0, "ENDTAB"), fmt(0, "ENDSEC")]
        out += [fmt(0, "SECTION"), fmt(2, "ENTITIES")]
        out += [fmt(c, v) for c, v in self.entities]
        out += [fmt(0, "ENDSEC"), fmt(0, "EOF")]
        with open(path, "w") as f:
            f.write("".join(out))


def export_shape(shape, path):
    """Write the edges of a flat (XY) shape to a DXF. Returns entity counts."""
    bb = shape.BoundBox
    if abs(bb.ZLength) > 1e-6:
        raise ValueError(f"shape is not flat in XY (Z extent {bb.ZLength:.3f} mm)")
    ox, oy = bb.XMin, bb.YMin

    def xy(v):
        return (v.x - ox, v.y - oy)

    dxf = Dxf()
    counts = {"LINE": 0, "CIRCLE": 0, "ARC": 0, "POLYLINE": 0}
    for edge in shape.Edges:
        if edge.Length < 1e-6:
            continue
        curve = edge.Curve
        kind = curve.__class__.__name__
        if kind in ("Line", "LineSegment"):
            v = edge.Vertexes
            dxf.line(xy(v[0].Point), xy(v[-1].Point))
            counts["LINE"] += 1
        elif kind == "Circle" and abs(abs(curve.Axis.z) - 1.0) < 1e-6:
            c, r = xy(curve.Center), curve.Radius
            if edge.isClosed():
                dxf.circle(c, r)
                counts["CIRCLE"] += 1
            else:
                p_start = edge.valueAt(edge.FirstParameter)
                p_end = edge.valueAt(edge.LastParameter)
                a1 = math.degrees(math.atan2(p_start.y - curve.Center.y,
                                             p_start.x - curve.Center.x))
                a2 = math.degrees(math.atan2(p_end.y - curve.Center.y,
                                             p_end.x - curve.Center.x))
                # DXF arcs run counter-clockwise from start to end angle.
                if curve.Axis.z > 0:
                    dxf.arc(c, r, a1, a2)
                else:
                    dxf.arc(c, r, a2, a1)
                counts["ARC"] += 1
        else:
            pts = edge.discretize(Deflection=CURVE_TOLERANCE)
            dxf.polyline([xy(p) for p in pts])
            counts["POLYLINE"] += 1
    dxf.save(path)
    return counts, (bb.XLength, bb.YLength)


def main():
    doc = open_document(FCSTD)
    doc.recompute()
    groups = doc.getObjectsByLabel(GROUP)
    if not groups:
        sys.exit(f"Can't find the group '{GROUP}' in the model.")
    os.makedirs(OUT_DIR, exist_ok=True)
    log(f"Model:  {doc.FileName}")
    log(f"Output: {os.path.abspath(OUT_DIR)}")

    exported = 0
    for obj in groups[0].Group:
        shape = getattr(obj, "Shape", None)
        if shape is None or shape.isNull() or not shape.Edges:
            log(f"  skipping {obj.Label} (no geometry)")
            continue
        path = os.path.join(OUT_DIR, safe_filename(obj.Label) + ".dxf")
        counts, (w, h) = export_shape(shape, path)
        summary = ", ".join(f"{n} {k}" for k, n in counts.items() if n)
        log(f"  {os.path.basename(path):<20} {w:6.1f} x {h:6.1f} mm   {summary}")
        exported += 1

    log(f"Done: {exported} DXF files")


if __name__ in ("__main__", "export_dxf") or not App.GuiUp:
    try:
        main()
    except SystemExit as e:
        if e.code not in (None, 0):
            print(f"ERROR: {e.code}", file=sys.stderr, flush=True)
        if not App.GuiUp:
            os._exit(0 if e.code in (None, 0) else 1)
        raise
    except Exception as e:  # make freecadcmd exit with an error code
        print(f"ERROR: {e}", file=sys.stderr, flush=True)
        if not App.GuiUp:
            os._exit(1)
        raise
    if not App.GuiUp:
        os._exit(0)
