"""Zema Slim - 4 options for the top (interaction) face. Same PCB, same key/OLED positions, only the lid top changes.
Graphics marked 'UV' are printed on the Vector4 UV printer; 'engrave' = modelled 0.3-0.5 mm deep in the print."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'source'))
import math
import cadquery as cq
import zema_slim_cad as z
from vtkhelp import scene

FONT_GEEZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'NotoSansEthiopic-Bold.ttf')  # Noto Sans Ethiopic (OFL)
T = z.Z_TOP
(VX, VY), _, _ = z.OLED_VIEW
PX, PY = z.KEYS["PLAY"]


def lid_base():
    return z.wall_cuts(z.make_lid_plain())


def decal(wp_shape, h=0.06):
    """thin UV-print layer on the top face (for rendering only)"""
    return wp_shape.extrude(h).translate((0, 0, T))


def drect(w, h, cx, cy, r=0.0):
    wp = cq.Workplane("XY").center(cx, cy).rect(w, h)
    return wp


def geez_decal(s, size, x, y, col=(0.1, 0.1, 0.12)):
    """Ge'ez text as a UV-print layer (OCCT can't cut these glyphs cleanly, and UV print is how it'd be made)"""
    g = cq.Workplane("XY").text(s, size, 0.08, fontPath=FONT_GEEZ, halign="center", valign="center").translate((x, y, T))
    return [(v, col) for v in g.solids().vals()]


def text(s, size, x, y, depth=0.4, font=None, kind="bold"):
    kw = dict(halign="center", valign="center", kind=kind)
    if font:
        kw["fontPath"] = font
    return cq.Workplane("XY").text(s, size, depth, **kw).translate((x, y, T - depth))


def tri(cx, cy, s, ang):
    pts = [(s * math.cos(math.radians(ang + a)), s * math.sin(math.radians(ang + a))) for a in (0, 120, 240)]
    return cq.Workplane("XY").polyline(pts).close().extrude(0.35).translate((cx, cy, T - 0.35))


def round_caps():
    return [z.make_cap(x, y) for x, y in z.KEYS.values()]


# ---------------------------------------------------------------- A: "Pad" - round recessed control pad
def option_a():
    lid = lid_base()
    pad = cq.Workplane("XY").circle(14.5).extrude(0.6).translate((PX, PY, T - 0.6))
    lid = lid.cut(pad)
    # raised bezel around the OLED window
    bez = cq.Workplane("XY").rect(29, 18).extrude(0.5).edges("|Z").fillet(2).cut(
        cq.Workplane("XY").rect(25, 14).extrude(2).edges("|Z").fillet(1).translate((0, 0, -0.5))).translate((VX, VY, T))
    lid = lid.union(bez)
    lid = lid.cut(text("ZEMA", 5, 26, -18))
    ring = cq.Workplane("XY").circle(14.5).circle(12.9)
    extras = [(decal(ring).translate((PX, PY, -0.6)).val(), (0.12, 0.12, 0.14))]
    return lid, extras, round_caps(), (0.95, 0.55, 0.15), "A  Pad: round recessed control pad + raised screen bezel"


# ---------------------------------------------------------------- B: "Staff" - dark screen band + music staff
def option_b():
    lid = lid_base()
    band_x1 = -10.5
    band = drect(band_x1 + z.OUT_W / 2, z.OUT_H, (-z.OUT_W / 2 + band_x1) / 2, 0)
    lid_shape = z.rrect(z.OUT_W, z.OUT_H, z.OUT_R, 1).val()
    band_solid = band.extrude(0.06).translate((0, 0, T)).intersect(cq.Workplane("XY").add(lid_shape).translate((0, 0, T - 0.5)))
    # 5-line music staff engraved bottom right + a note, brand in Ge'ez + Latin
    for i in range(5):
        lid = lid.cut(cq.Workplane("XY").rect(34, 0.5).extrude(0.4).translate((21.5, -22 + i * 2.2, T - 0.4)))
    note = cq.Workplane("XY").ellipse(1.6, 1.1).extrude(0.4).rotate((0, 0, 0), (0, 0, 1), 25).translate((33, -17.6, T - 0.4)) \
        .union(cq.Workplane("XY").rect(0.5, 8).extrude(0.4).translate((34.4, -13.8, T - 0.4)))
    lid = lid.cut(note)
    band_solid = band_solid.cut(cq.Workplane('XY').center(VX, VY).rect(*z.WINDOW).extrude(5).translate((0, 0, T - 1)))
    extras = [(band_solid.val(), (0.1, 0.1, 0.12))]
    frame = cq.Workplane("XY").center(VX, VY).rect(28.5, 17.5).rect(25.4, 14.4)
    extras.append((decal(frame).translate((0, 0, 0.02)).val(), (0.85, 0.5, 0.12)))
    extras += geez_decal("ዜማ", 7, 30, 14, (0.1, 0.1, 0.12))
    lid = lid.cut(text("ZEMA", 3.2, 30, 6.5, depth=0.3))
    return lid, extras, round_caps(), (0.93, 0.92, 0.88), "B  Staff: dark screen band, engraved music staff, ዜማ"


# ---------------------------------------------------------------- C: "Tibeb" - Ethiopian woven border (UV print)
def option_c():
    lid = lid_base()
    lid = lid.cut(text("ZEMA", 3.2, 29, 3.5, depth=0.3))
    extras = geez_decal("ዜማ", 7, 29, 11, (0.15, 0.15, 0.17))
    cols = [(0.05, 0.55, 0.25), (0.98, 0.8, 0.1), (0.85, 0.12, 0.12)]
    y0, w = -20.5, z.OUT_W - 10
    # three coloured stripes + a row of diamonds in the middle stripe
    for i, (dy, h) in enumerate([(-3.0, 1.0), (0, 3.6), (3.0, 1.0)]):
        extras.append((decal(drect(w, h, 0, y0 + dy)).val(), cols[i]))
    n = 18
    for k in range(n):
        x = -w / 2 + (k + 0.5) * w / n
        d = cq.Workplane("XY").polyline([(x - 1.7, y0), (x, y0 + 1.7), (x + 1.7, y0), (x, y0 - 1.7)]).close()
        extras.append((d.extrude(0.08).translate((0, 0, T)).val(), cols[0] if k % 2 else cols[2]))
        dot = cq.Workplane("XY").circle(0.45).extrude(0.1).translate((x, y0, T))
        extras.append((dot.val(), (1, 1, 1)))
    return lid, extras, round_caps(), (0.96, 0.95, 0.9), "C  Tibeb: Ethiopian woven border (UV print), ዜማ"


# ---------------------------------------------------------------- D: "Cross" - minimal, square keys in a plus recess
def option_d():
    lid = z.wall_cuts(z.make_lid_plain(key_holes=False))
    arm = 7.6
    plus = cq.Workplane("XY").rect(arm, 2 * 9.5 + arm).extrude(0.6).union(
        cq.Workplane("XY").rect(2 * 9.5 + arm, arm).extrude(0.6))
    plus = plus.edges("|Z").fillet(1.2).translate((PX, PY - 0.0, T - 0.6))
    lid = lid.cut(plus)
    caps = []
    for x, y in z.KEYS.values():
        lid = lid.cut(cq.Workplane("XY").rect(6.6, 6.6).extrude(10).edges("|Z").fillet(1.0).translate((x, y, 0)))
        flange = cq.Workplane("XY").rect(8.2, 8.2).extrude(z.INNER_TOP - z.KEY_H - 0.05).edges("|Z").fillet(1.5)
        stem = cq.Workplane("XY").rect(6.2, 6.2).extrude(z.LID_T + 0.2).edges("|Z").fillet(0.9) \
            .translate((0, 0, z.INNER_TOP - z.KEY_H - 0.05))
        caps.append(flange.union(stem).faces(">Z").edges().fillet(0.4).translate((x, y, z.KEY_H)))
    lid = lid.cut(text("zema", 4, 30, -21, depth=0.3, kind="regular"))
    extras = []
    return lid, extras, caps, (0.22, 0.24, 0.27), "D  Cross: minimal dark shell, square keys in a + recess"


if __name__ == "__main__":
    acr = z.make_acrylic().val()
    oled = [ch.obj.val() for ch in z.make_pcb().children if ch.name == "OLED_glass"][0]
    cam = ((0, 0, 0), (0, -70, 260), 1.55)
    for fn, tag in [(option_a, "A"), (option_b, "B"), (option_c, "C"), (option_d, "D")]:
        lid, extras, caps, col, title = fn()
        items = [(oled, (0.02, 0.02, 0.04), 1, 0), (lid.val(), col, 1, 0), (acr, (0.75, 0.88, 1.0), 0.35, 0)]
        items += [(c.val(), (0.13, 0.13, 0.15) if tag != "D" else (0.85, 0.85, 0.82), 1, 0) for c in caps]
        items += [(s, c, 1, 0) for s, c in extras]
        scene(items, f"top_{tag}.png", cam, size=(1200, 860))
        print(tag, title)
